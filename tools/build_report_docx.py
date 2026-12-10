"""Build the experiment report from the retained DOCX style package.

The normal python-docx runtime is unavailable in this environment, so this
builder patches only the WordprocessingML package parts required for content
and adds the report images. All other template parts are copied unchanged.
"""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = next(p for p in (ROOT / "materials").glob("*.docx") if "PRD" not in p.name)
OUTPUT = ROOT / "实验四报告_郭梦真_2024280011.docx"
ASSETS = ROOT / "report_assets"
RESULTS = ROOT / "results"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
CP_NS = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
DC_NS = "http://purl.org/dc/elements/1.1/"
DCTERMS_NS = "http://purl.org/dc/terms/"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"

for prefix, uri in {
    "w": W_NS,
    "r": R_NS,
    "wp": WP_NS,
    "a": A_NS,
    "pic": PIC_NS,
    "cp": CP_NS,
    "dc": DC_NS,
    "dcterms": DCTERMS_NS,
    "xsi": XSI_NS,
}.items():
    ET.register_namespace(prefix, uri)


def q(name: str) -> str:
    prefix, local = name.split(":", 1)
    return f"{{{dict(w=W_NS, r=R_NS, wp=WP_NS, a=A_NS, pic=PIC_NS)[prefix]}}}{local}"


def node(name: str, attrs: dict | None = None, text: str | None = None):
    converted = {
        (q(key) if ":" in key else key): str(value)
        for key, value in (attrs or {}).items()
    }
    element = ET.Element(q(name), converted)
    if text is not None:
        element.text = str(text)
    return element


def sub(parent, name: str, attrs: dict | None = None, text: str | None = None):
    element = node(name, attrs, text)
    parent.append(element)
    return element


def set_font(rpr, font="宋体", size=21, color="222222", bold=False, italic=False):
    fonts = sub(rpr, "w:rFonts", {"w:ascii": font, "w:hAnsi": font, "w:eastAsia": font})
    if bold:
        sub(rpr, "w:b")
        sub(rpr, "w:bCs")
    if italic:
        sub(rpr, "w:i")
        sub(rpr, "w:iCs")
    sub(rpr, "w:color", {"w:val": color})
    sub(rpr, "w:sz", {"w:val": str(size)})
    sub(rpr, "w:szCs", {"w:val": str(size)})
    sub(rpr, "w:lang", {"w:val": "en-US", "w:eastAsia": "zh-CN"})
    return fonts


def make_run(
    text: str,
    *,
    bold=False,
    italic=False,
    font="宋体",
    size=21,
    color="222222",
):
    run = node("w:r")
    rpr = sub(run, "w:rPr")
    set_font(rpr, font=font, size=size, color=color, bold=bold, italic=italic)
    text_node = sub(run, "w:t", text=text)
    if text[:1].isspace() or text[-1:].isspace():
        text_node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return run


def paragraph(
    text: str = "",
    *,
    style="Normal",
    align=None,
    bold=False,
    italic=False,
    font="宋体",
    size=21,
    color="222222",
    before=0,
    after=120,
    line=276,
    first_indent=None,
    keep_next=False,
    keep_lines=False,
):
    p = node("w:p")
    ppr = sub(p, "w:pPr")
    if style:
        sub(ppr, "w:pStyle", {"w:val": style})
    if keep_next:
        sub(ppr, "w:keepNext")
    if keep_lines:
        sub(ppr, "w:keepLines")
    sub(ppr, "w:spacing", {"w:before": str(before), "w:after": str(after), "w:line": str(line), "w:lineRule": "auto"})
    if align:
        sub(ppr, "w:jc", {"w:val": align})
    if first_indent is not None:
        sub(ppr, "w:ind", {"w:firstLine": str(first_indent)})
    if text:
        p.append(make_run(text, bold=bold, italic=italic, font=font, size=size, color=color))
    return p


def heading(text: str, level=1):
    return paragraph(text, style=f"Heading{level}", keep_next=True, keep_lines=True)


def bullet(text: str, level=0):
    p = paragraph(
        "",
        before=0,
        after=80,
        line=276,
    )
    ppr = p.find(q("w:pPr"))
    sub(ppr, "w:ind", {"w:left": str(420 + level * 360), "w:hanging": "240"})
    p.append(make_run("• " if level == 0 else "– ", bold=False, size=21))
    p.append(make_run(text, size=21))
    return p


def code_line(text: str):
    p = paragraph("", before=0, after=60, line=240)
    ppr = p.find(q("w:pPr"))
    sub(ppr, "w:ind", {"w:left": "420"})
    p.append(make_run(text, font="Consolas", size=18, color="1f2933"))
    return p


def page_break():
    p = node("w:p")
    run = sub(p, "w:r")
    sub(run, "w:br", {"w:type": "page"})
    return p


def add_table_borders(tbl_pr):
    borders = sub(tbl_pr, "w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        sub(borders, f"w:{edge}", {"w:val": "single", "w:sz": "4", "w:space": "0", "w:color": "D9D9D9"})


def cell_margin(tc_pr):
    mar = sub(tc_pr, "w:tcMar")
    for edge, width in (("top", 100), ("left", 110), ("bottom", 100), ("right", 110)):
        sub(mar, f"w:{edge}", {"w:w": str(width), "w:type": "dxa"})


def make_cell(text, width, *, header=False, align="left", shading=None):
    tc = node("w:tc")
    tcpr = sub(tc, "w:tcPr")
    sub(tcpr, "w:tcW", {"w:w": str(width), "w:type": "dxa"})
    cell_margin(tcpr)
    sub(tcpr, "w:vAlign", {"w:val": "center"})
    if shading:
        sub(tcpr, "w:shd", {"w:fill": shading})
    lines = text if isinstance(text, (list, tuple)) else [str(text)]
    for index, line in enumerate(lines):
        p = paragraph(
            str(line),
            align=align,
            bold=header,
            size=18 if header else 18,
            after=0,
            line=250 if len(str(line)) < 30 else 270,
        )
        tc.append(p)
    return tc


def make_table(headers, rows, widths, *, caption=None, font_size=18):
    if caption:
        cap = paragraph(caption, align="center", bold=True, size=18, before=60, after=80, keep_next=True)
    else:
        cap = None
    tbl = node("w:tbl")
    tblpr = sub(tbl, "w:tblPr")
    sub(tblpr, "w:tblStyle", {"w:val": "TableGrid"})
    sub(tblpr, "w:tblW", {"w:w": str(sum(widths)), "w:type": "dxa"})
    sub(tblpr, "w:jc", {"w:val": "center"})
    sub(tblpr, "w:tblLayout", {"w:type": "fixed"})
    add_table_borders(tblpr)
    grid = sub(tbl, "w:tblGrid")
    for width in widths:
        sub(grid, "w:gridCol", {"w:w": str(width)})

    head_row = sub(tbl, "w:tr")
    head_pr = sub(head_row, "w:trPr")
    sub(head_pr, "w:cantSplit")
    sub(head_pr, "w:tblHeader")
    for value, width in zip(headers, widths):
        head_row.append(make_cell(value, width, header=True, align="center", shading="DCE7F2"))

    for row_index, row in enumerate(rows):
        tr = sub(tbl, "w:tr")
        trpr = sub(tr, "w:trPr")
        sub(trpr, "w:cantSplit")
        fill = "F7F9FB" if row_index % 2 else None
        for col_index, (value, width) in enumerate(zip(row, widths)):
            is_short = len(str(value)) <= 10
            align = "center" if col_index == 0 and is_short else "left"
            tr.append(make_cell(value, width, align=align, shading=fill))

    if len(rows) <= 9:
        table_rows = tbl.findall(q("w:tr"))
        for tr in table_rows[:-1]:
            for p in tr.findall(".//" + q("w:p")):
                ppr = p.find(q("w:pPr"))
                if ppr is not None and ppr.find(q("w:keepNext")) is None:
                    ppr.insert(0, node("w:keepNext"))
    return cap, tbl


class ReportBuilder:
    def __init__(self):
        self.body = node("w:body")
        self.next_rid = 11
        self.next_doc_pr = 1
        self.media = {}

    def add(self, element, parent=None):
        (parent if parent is not None else self.body).append(element)

    def para(self, text, **kwargs):
        self.add(paragraph(text, **kwargs))

    def table(self, headers, rows, widths, caption=None):
        cap, tbl = make_table(headers, rows, widths, caption=caption)
        if cap is not None:
            self.add(cap)
        self.add(tbl)
        self.add(paragraph("", after=80))

    def image(self, path: Path, *, width_in=6.25, caption="", alt=""):
        rid = f"rId{self.next_rid}"
        self.next_rid += 1
        media_name = f"image{len(self.media) + 1}.png"
        self.media[rid] = (f"word/media/{media_name}", path)
        with Image.open(path) as im:
            px_width, px_height = im.size
        width_emu = int(width_in * 914400)
        height_emu = int(width_emu * px_height / px_width)

        p = node("w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:keepNext")
        sub(ppr, "w:jc", {"w:val": "center"})
        sub(ppr, "w:spacing", {"w:before": "80", "w:after": "40"})
        run = sub(p, "w:r")
        drawing = sub(run, "w:drawing")
        inline = sub(
            drawing,
            "wp:inline",
            {"distT": "0", "distB": "0", "distL": "0", "distR": "0"},
        )
        sub(inline, "wp:extent", {"cx": str(width_emu), "cy": str(height_emu)})
        sub(inline, "wp:effectExtent", {"l": "0", "t": "0", "r": "0", "b": "0"})
        doc_pr = sub(
            inline,
            "wp:docPr",
            {"id": str(self.next_doc_pr), "name": f"Figure {self.next_doc_pr}", "descr": alt},
        )
        self.next_doc_pr += 1
        sub(doc_pr, "a:hlinkClick", {"r:id": ""}) if False else None
        frame_pr = sub(inline, "wp:cNvGraphicFramePr")
        sub(frame_pr, "a:graphicFrameLocks", {"noChangeAspect": "1"})
        graphic = sub(inline, "a:graphic")
        graphic_data = sub(graphic, "a:graphicData", {"uri": PIC_NS})
        pic = sub(graphic_data, "pic:pic")
        nv_pic = sub(pic, "pic:nvPicPr")
        sub(nv_pic, "pic:cNvPr", {"id": "0", "name": media_name, "descr": alt})
        pic_lock = sub(nv_pic, "pic:cNvPicPr")
        sub(pic_lock, "a:picLocks", {"noChangeAspect": "1", "noChangeArrowheads": "1"})
        fill = sub(pic, "pic:blipFill")
        sub(fill, "a:blip", {"r:embed": rid})
        stretch = sub(fill, "a:stretch")
        sub(stretch, "a:fillRect")
        sp_pr = sub(pic, "pic:spPr", {"bwMode": "auto"})
        xfrm = sub(sp_pr, "a:xfrm")
        sub(xfrm, "a:off", {"x": "0", "y": "0"})
        sub(xfrm, "a:ext", {"cx": str(width_emu), "cy": str(height_emu)})
        geom = sub(sp_pr, "a:prstGeom", {"prst": "rect"})
        sub(geom, "a:avLst")
        self.add(p)

        if caption:
            self.add(paragraph(caption, align="center", italic=True, size=18, color="4B5563", after=120, keep_lines=True))

    def section_properties(self):
        sect = node("w:sectPr")
        sub(sect, "w:headerReference", {"w:type": "default", "r:id": "rId9"})
        sub(sect, "w:footerReference", {"w:type": "default", "r:id": "rId10"})
        sub(sect, "w:pgSz", {"w:w": "11906", "w:h": "16838"})
        sub(
            sect,
            "w:pgMar",
            {
                "w:top": "1134",
                "w:right": "1247",
                "w:bottom": "1020",
                "w:left": "1247",
                "w:header": "720",
                "w:footer": "720",
                "w:gutter": "0",
            },
        )
        sub(sect, "w:cols", {"w:space": "720"})
        sub(sect, "w:docGrid", {"w:linePitch": "312"})
        self.add(sect)


def build_content(report: ReportBuilder):
    # Cover
    report.para("", before=900, after=0)
    report.add(paragraph("现代交换原理实验四报告", style="Title", align="center", after=180))
    report.add(paragraph("小型数字程控交换机综合项目", style="Subtitle", align="center", after=360))

    meta_rows = [
        ("姓名", "郭梦真"),
        ("完整学号", "2024280011"),
        ("班级", "24级电信05班"),
        ("实验日期", "2026-12-10"),
        ("GitHub 用户名", "15890693622"),
        ("远程提交", "本地提交 419d5cc；origin 已配置；PR 尚未创建"),
        ("完成状态", "20/20 场景通过；本地 51 项结构与代码检查通过"),
    ]
    report.table(["项目", "本人填写"], meta_rows, [2500, 6912])
    report.para(
        "本报告记录 8 个本地分机与 2 条模拟中继的完整呼叫控制、资源占用、双向 T/S 交换、超时清理、话单统计和验收结果。",
        align="center",
        size=20,
        before=220,
        after=0,
    )
    report.add(page_break())

    h1 = lambda text: report.add(heading(text, 1))
    h2 = lambda text: report.add(heading(text, 2))
    h3 = lambda text: report.add(heading(text, 3))

    # 1 Overview
    h1("一 实验概述")
    h2("1.1 实验背景与目标")
    report.para(
        "实验一至实验三分别建立了交换方式、T/S 数字交换网络以及用户事件与呼叫控制的基础。本次实验把这些单项能力组合成一个小型数字程控交换机：8 个分机通过链路 0 的 TS1 至 TS8 接入，2 条模拟中继通过链路 1 的 TS9、TS10 接入。系统需要在同一份真实运行状态上完成号码分析、资源申请、振铃、应答、双向接路、挂机释放、超时处理、话单生成和统计输出。",
    )
    report.para(
        "本实验的目标不是得到一个只会显示 CONNECTED 的界面，而是建立能够交叉验证的数据链。一个呼叫是否真正接通，至少同时满足四项条件：Call 状态为 CONNECTED；用户或中继资源仍归属该 call_id；双向 T 映射和 S 映射存在；PCM 输出字节按预定方向交换。释放时也必须在 owners、tables.pairs、T/S 映射和话单四个位置得到一致结果。",
    )

    h2("1.2 系统组成与实验边界")
    report.table(
        ["对象", "编号", "端点或职责", "本次约束"],
        [
            ("本地分机", "1001—1008", "链路 0，TS1—TS8", "真实摘挂机状态；呼叫结束后仍需真实挂机"),
            ("中继 T1", "9001 等", "链路 1，TS9", "模拟外线通道，可手动 ANSWER/HANGUP"),
            ("中继 T2", "9002 等", "链路 1，TS10", "同一时刻承载一通双向呼叫"),
            ("路由", "9 + 三位号码", "长度 4，组 OUT", "配置驱动，支持最长前缀覆盖"),
            ("时钟", "整数毫秒", "事件队列串行执行", "不收号重置；旧 TIMEOUT 不得生效"),
            ("交换网络", "2 × 32 时隙", "T 调制时隙，S 调制链路", "保留 TS0、TS16；空闲码 0xD5"),
        ],
        [1500, 1600, 2800, 3512],
        caption="表 1  系统对象、端点与实验边界",
    )
    report.para(
        "外线是可重复操作的软件端点，不接真实电话网；实验不要求 SIP、媒体编码、麦克风、云端部署或操作系统实时调度。所有事件由同一逻辑时钟推进，同一毫秒内保持入队顺序，因此实验关注控制逻辑与交换资源的一致性，而不关注真实网络抖动。",
    )

    h2("1.3 本次完成情况")
    report.table(
        ["检查项", "实际结果", "判定"],
        [
            ("二十个确定性场景", "20/20 passed", "通过"),
            ("中继耗尽统计", "attempts=3，answered=2，active=2，trunks_used=2", "与规范一致"),
            ("本地双向 PCM", "TS1=3、TS2=6 交换为 TS1=6、TS2=3", "通过"),
            ("外线双向 PCM", "1001 收到 128，T1 收到 3", "通过"),
            ("释放后资源", "owners 与 pairs 清空，映射删除，输出恢复 0xD5", "通过"),
            ("过程文档结构", "SPEC、PLAN、REPORT、AI_LOG、ACCEPTANCE", "51 项本地检查通过"),
        ],
        [2500, 5200, 1712],
        caption="表 2  本次实验的主要完成结果",
    )

    # 2 Spec and plan
    h1("二 规格与开发计划")
    h2("2.1 用户与功能范围")
    report.para(
        "学生通过确定性场景脚本或浏览器操作台发起呼叫，任课教师通过自动评分、运行日志、话单和资源图检查系统。功能范围包括号码完整性判断、最长前缀出局路由、本地与中继资源预留、监听真实摘挂机、外线 ANSWER/HANGUP、双向 T/S 建路和释放、代次定时器、话单与运行统计。交互界面是同一 Project 状态的一个观察与操作入口，不单独保存业务状态。",
    )
    report.para(
        "号码表与路由表全部通过参数传入，不允许写死 1001、9001 或四位长度。资源池只负责原子归属，Project 负责资源键选择与业务原因；Records 只处理已结束呼叫和汇总；T/S 框架只根据控制表执行数据搬运。模块边界明确后，可以用单元测试分别发现配置、状态和交换网络中的错误。",
    )
    h2("2.2 任务分解与先后依赖")
    report.table(
        ["阶段", "实现内容", "前置依赖", "阶段验收"],
        [
            ("1", "resolve：本地完整号码、SELF_CALL、最长前缀路由", "用户表、路由表", "路由 6 项测试通过"),
            ("2", "ResourcePool：全量检查、原子写入、按归属释放", "call_id 与资源键定义", "资源 6 项测试通过"),
            ("3", "Records：话单字段、时长和运行统计", "ENDED、answer_ms、end_ms", "统计 6 项测试通过"),
            ("4", "Project：摘挂机、拨号、应答、超时和清理", "路由、资源、T/S 接口", "本地与外线各接通一通"),
            ("5", "联调：20 个场景、5 个结果文件、资源图", "四个核心模块", "20/20 场景通过"),
            ("6", "自拟测试、过程文档、Word 报告", "真实运行证据", "全部结构与内容检查通过"),
        ],
        [900, 3450, 2500, 2562],
        caption="表 3  开发任务、依赖与阶段验收",
    )
    report.para(
        "先稳定号码与资源，再接续状态机，原因在于号码分析决定资源键，而资源池决定呼叫应进入振铃还是直接结束。话单虽然位于流程末端，但其 0 ms 应答、未应答时长为 0、接通率分母等边界必须尽早定义，否则状态机容易只在正常通话上正确。",
    )

    h2("2.3 关键设计决策")
    bullets = [
        "完整本地号码优先于出局路由；出局只在号码长度达到路由声明长度时匹配，并在多个候选中选择最长前缀。",
        "资源申请先检查全部键，再一次性写入；失败时 owners 保持原状，相同呼叫重复申请等价于成功。",
        "本地被叫和中继都在 RINGING 阶段预留，忙线或中继耗尽在接路前结束，不影响已有活动呼叫。",
        "超时通过 token、timer_kind 和当前 state 三重校验过滤，旧事件保留在日志中但不改变状态。",
        "finish 作为唯一释放入口且必须幂等，第一次写话单，后续调用不再修改状态或资源。",
    ]
    for item in bullets:
        report.add(bullet(item))

    h2("2.4 可检查的验收条件")
    report.para(
        "标准代码检查命令为 pytest grading/test_routing.py grading/test_resources.py -q、pytest grading student_tests -q；整机命令为 python -m src.run_experiment。验收不仅要求输出 20/20，还要求 JSON 与日志重新运行后完全一致，中继统计满足固定数值，PCM 字节满足手算结果，释放后归属表和映射为空。",
    )
    for line in [
        "python -m pytest grading/test_routing.py grading/test_resources.py -q",
        "python -m src.run_experiment",
        "python -m pytest grading student_tests -q",
    ]:
        report.add(code_line(line))

    # 3 Principles
    h1("三 原理与手算")
    h2("3.1 从用户事件到交换资源的数据流")
    report.image(
        ASSETS / "system_flow.png",
        width_in=6.35,
        caption="图 1  用户事件、呼叫控制、T/S 交换与运行证据的关系",
        alt="系统从用户事件进入 Project 呼叫控制，调用 Routing 与 ResourcePool，再经过 T/S 交换网络输出状态、PCM、话单和统计。",
    )
    report.para(
        "用户摘机后，Project 创建唯一 C 编号并申请主叫资源。拨号事件只交给当前处于 COLLECTING 的主叫；每位数字先追加到 Call.digits，再执行号码分析。INCOMPLETE 继续等待，INVALID、SELF_CALL、USER_BUSY、NO_TRUNK 或 NO_ROUTE 直接结束并清理。LOCAL 或 TRUNK 成功后取消收号计时、进入 RINGING 并启动 10000 ms 振铃计时。",
    )
    report.para(
        "本地被叫真实摘机或外线发送 ANSWER 时，Project 调用 connect_pair。该函数先检查两个方向的目的时隙是否已被 T 映射占用、目的端点是否已被 S 映射占用，所有方向都可用后才统一写入控制表。接路成功才记录 answer_ms 并进入 CONNECTED。挂机、振铃取消、超时和网络拒绝统一调用 finish。",
    )

    h2("3.2 呼叫状态与定时器")
    report.image(
        ASSETS / "call_state_machine.png",
        width_in=6.25,
        caption="图 2  呼叫状态迁移与过期定时器过滤",
        alt="呼叫从收号进入振铃、通话和结束；收号超时、无人应答、取消与网络失败进入结束并生成话单。",
    )
    report.para(
        "Call 只接受 COLLECTING、RINGING、CONNECTED、ENDED 四种状态。DIAL 起点是摘机时刻，数字输入不重置 5000 ms 总时限；RING 从开始振铃起计 10000 ms。每次 arm 增加 token，超时事件携带当时的 token 和 timer_kind。只有 token 等于当前代次、事件类型等于当前计时类型，并且状态仍是 COLLECTING 或 RINGING 时，超时才产生动作。",
    )
    report.para(
        "例如本地呼叫在 400 ms 收号完成，当前 token 从 1 推进到 3。5000 ms 到达的旧 DIAL 超时仍会被记录，但其 token 与 RING 类型均不匹配，因此 400 至 10400 ms 状态保持 RINGING。10400 ms 的有效 RING 超时才结束为 NO_ANSWER。这样的设计还能处理同一毫秒的数字与超时竞争：先入队的事件先执行，后到数字若发现呼叫已结束则被忽略。",
    )

    h2("3.3 原子资源申请与释放")
    report.para(
        "owners 使用“资源键 → call_id”字典。用户键形如 user:1001，中继键形如 trunk:T1。acquire 首先把 keys 转为列表并检查重复键；随后遍历全部键，只要任一键属于其他 call_id，就立即返回 False，不执行任何写入。全部键可用后，再统一写入当前 call_id。因此失败后的归属表与调用前完全相同。",
    )
    report.para(
        "release 只删除 owner 等于指定 call_id 的键，返回删除数量。重复释放返回 0，不会错误清空另一通呼叫的资源。finish 在同一次状态迁移中调用 disconnect_pair、release、cancel 和 make_record，避免不同分支只清理一部分。仍在摘机的本地用户加入 waiting；只有收到真实 ONHOOK 后才从 waiting 删除并可再次摘机。",
    )

    h2("3.4 双向 T/S 交换手算")
    report.para(
        "每个方向先在输入链路执行 T 交换，把源时隙搬到目的时隙，再由 S 交换把目的时隙搬到目的链路。控制表采用“输出指向输入”的表示。输入帧 0 的单链表公式为 value(link, slot)=101×link+3×slot+17×frame_id。",
    )
    report.table(
        ["通话", "源/目的端点", "输入样值", "交换后结果"],
        [
            ("1001 ↔ 1002", "(0,1) ↔ (0,2)", "TS1=3，TS2=6", "输出 TS1=6，TS2=3"),
            ("1001 → T1", "(0,1) → (1,9)", "本地 TS1=3", "T1 TS9=3"),
            ("T1 → 1001", "(1,9) → (0,1)", "T1 TS9=101+27=128", "1001 TS1=128"),
        ],
        [1700, 2600, 2400, 2712],
        caption="表 4  本地与外线双向 PCM 手算",
    )
    report.para(
        "以 1001 与 1002 为例，正向 T 映射把链路 0 的 TS1 写入 TS2，反向把 TS2 写入 TS1；由于两端同处链路 0，S 映射保持链路 0。外线通话则跨两条链路：1001 到 T1 的方向执行 T(link0, dst9←src1) 和 S(link1, TS9←link0)，反向执行 T(link1, dst1←src9) 和 S(link0, TS1←link1)。输入帧 k 的结果在输出帧 k+1 可用，TS0 与 TS16 保留位原样透传。",
    )
    report.para(
        "挂机后 disconnect_pair 删除两个方向的 T 映射和 S 映射，tables.pairs 不再包含该 call_id。业务时隙没有控制项时，T/S 函数初始化为 0xD5，因此可直接用输出字节确认旧话路已经消失。该检查比只看 Call 状态更可靠：控制状态结束但映射残留时，输出仍会暴露错误。",
    )

    h2("3.5 话单与运行统计")
    report.para(
        "make_record 只接受 ENDED 且具有 end_ms 的呼叫。callee 字段保存 call.digits，即用户实际拨打的号码。若 answer_ms 为 null，则话单 answer_ms 为 null、duration_ms 为 0；若应答发生在 0 ms，也以“answer_ms is not None”判断，时长仍为 end_ms−answer_ms。不能把 0 当作未应答。",
    )
    for line in [
        "duration_ms = 0                         # 未应答",
        "duration_ms = end_ms - answer_ms        # 已应答（answer_ms 可为 0）",
        "answer_rate = answered / attempts       # attempts 为 0 时返回 0.0",
    ]:
        report.add(code_line(line))
    report.para(
        "summarize 根据 calls 统计 attempts、answered、completed、active 和接通率，根据 records 累加已结束话单时长与结束原因，根据 owners 统计占用中的中继键。这样活动呼叫即使尚未生成话单，也仍会计入 answered 和 active；中继耗尽场景中两通活动呼叫保持 answered=2，第三通失败话单令 completed=1、reasons=NO_TRUNK:1。",
    )

    # 4 Implementation
    h1("四 实现说明")
    h2("4.1 号码分析与最长前缀路由")
    report.para(
        "resolve 首先拒绝非字符串和任何非 ASCII 数字字符，再把 users 转换成字符串集合。当前 digits 命中完整本地号码时，等于 caller 返回 SELF_CALL，否则返回 LOCAL。路由配置在分析前完成前缀、长度与重复项校验；只有 len(digits) 等于 route.length 且 digits 以 prefix 开头时，才算完成出局号码，并在候选中按 len(prefix) 取最大值。",
    )
    report.table(
        ["当前号码", "结果", "动作"],
        [
            ("空串、1、10、100", "INCOMPLETE", "继续收号"),
            ("1002", "LOCAL(target=1002)", "申请被叫资源"),
            ("1001（主叫 1001）", "SELF_CALL", "以 SELF_CALL 结束"),
            ("9001", "TRUNK(group=OUT)", "申请 T1 或 T2"),
            ("7、1009、90011、9x01", "INVALID", "立即清理并写失败话单"),
        ],
        [2600, 3400, 3412],
        caption="表 5  号码分析的主要结果",
    )

    h2("4.2 资源池与中继选择")
    report.para(
        "原子申请通过“先检查全部、后统一写入”实现。对同一 call_id 已占用的键，再次 acquire 可成功；若另一个 call_id 占用其中任一键，则整体失败。重复键会在任何写入前抛出 ValueError。中继选择保持 T1、T2 的配置顺序，只检查 trunk 键；用户键由本地呼叫流程单独申请。这样中继耗尽时只结束当前呼叫，不触碰既有 owners 和话路。",
    )

    h2("4.3 呼叫控制与幂等释放")
    report.para(
        "OFFHOOK 处理先识别该用户是否为某个本地 RINGING 呼叫的被叫。如果是，调用 answer；若已参与其他活动呼叫，只更新真实 hook，不新建 Call。否则生成新的 C 编号、占用主叫并启动 DIAL。DIGIT 只查找该用户处于 COLLECTING 的呼叫，追加数字后调用 dial。完整本地号检查目标 hook、WAITING 和资源归属；完整出局号检查 OUT 组与中继可用性。",
    )
    report.para(
        "ANSWER 只处理携带 call_id 且 trunk 非空的活动外线呼叫。HANGUP 同样只对外线生效。本地用户挂机使用 ONHOOK，并直接把真实 hook 置 0。finish 首次结束时记录 now、原因和话单，释放资源并取消计时；第二次调用发现 state 已是 ENDED，直接返回，因此重复挂机不会生成第二张话单。",
    )

    h2("4.4 话单与统计模块")
    report.para(
        "话单字段固定为 call_id、caller、callee、start_ms、answer_ms、end_ms、duration_ms、reason、trunk。未应答原因包括 INVALID、SELF_CALL、USER_BUSY、NO_TRUNK、DIAL_TIMEOUT、NO_ANSWER、CALLER_CANCEL、NETWORK_BUSY 和 NO_ROUTE。已接通后的正常结束统一使用 NORMAL_CLEAR。records 与 calls 分离保存，使历史话单不会被后续状态修改。",
    )

    # 5 Results
    h1("五 运行结果与分析")
    h2("5.1 二十个场景全部通过")
    report.para(
        "整机命令 python -m src.run_experiment 的实际输出为 20/20 scenarios passed。场景脚本全部调用真实 Project 接口，并未把 passed 字段直接写成 true。每个场景结束后收集 logs 与 records，再统一写入 JSON 和 JSONL。重新运行 run_all 后，与磁盘保存的 scenario_results、call_events 和 cdr 逐项一致。",
    )
    scenario_rows = [
        ("local_pcm", "本地双向 PCM 字节交换"),
        ("local_release", "主叫挂机释放与 400 ms 话单"),
        ("peer_release", "被叫挂机释放"),
        ("duplicate_release", "重复 finish 只写一张话单"),
        ("wait_onhook", "仍摘机用户进入 WAITING"),
        ("stale_timer", "旧 DIAL 超时不影响 RINGING/CONNECTED"),
        ("concurrent_local", "两通本地呼叫并发接路"),
        ("busy_preserves", "被叫忙不破坏已有通话"),
        ("trunk_pcm", "本地与 T1 双向字节交换"),
        ("trunk_release", "外线 HANGUP 释放中继"),
        ("trunk_reuse", "T1 释放后重新分配"),
        ("trunk_exhaustion", "第三通出局 NO_TRUNK"),
        ("invalid", "非法号码 INVALID"),
        ("self_call", "自呼 SELF_CALL"),
        ("dial_timeout", "总收号时限 DIAL_TIMEOUT"),
        ("no_answer", "振铃超时 NO_ANSWER"),
        ("cancel_ringing", "振铃阶段主叫取消"),
        ("network_failure", "交换映射冲突 NETWORK_BUSY"),
        ("duplicate_sample", "重复摘机采样不新建呼叫"),
        ("no_route", "不存在路由组 NO_ROUTE"),
    ]
    report.table(["场景", "验证内容"], scenario_rows, [2800, 6612], caption="表 6  二十个确定性场景及验证内容")

    h2("5.2 中继耗尽与资源占用")
    report.para(
        "中继耗尽场景让 1001、1002、1003 同时拨出局号码。前两通在 400 ms 接收完整后分别占用 T1、T2；第三通发现无可用中继，以 NO_TRUNK 结束。800 ms 两通外线 ANSWER 后，occupancy 仍为 2，因为中继在振铃阶段已经预留。资源图的上图显示 0→2 的阶跃，而不是等到应答才跳变。",
    )
    report.image(
        RESULTS / "resource_timeline.png",
        width_in=6.25,
        caption="图 3  中继耗尽与 T1 释放复用资源阶梯图",
        alt="上图显示两通出局呼叫在 400 毫秒占满两条中继；下图显示 T1 在 1200 毫秒释放并在 1700 毫秒重新使用。",
    )
    report.table(
        ["指标", "实际值", "解释"],
        [
            ("attempts", "3", "三次出局呼叫尝试"),
            ("answered", "2", "C1、C2 已在 800 ms 应答"),
            ("completed", "1", "C3 已结束且只有一张话单"),
            ("active", "2", "C1、C2 仍为活动通话"),
            ("answer_rate", "2/3 ≈ 66.7%", "接通数除以全部尝试"),
            ("trunks_used", "2", "T1、T2 均处于占用"),
            ("duration_ms", "0", "两通活动呼叫尚无结束话单"),
            ("reasons", "NO_TRUNK: 1", "第三通唯一结束原因"),
        ],
        [2200, 3100, 4112],
        caption="表 7  中继耗尽场景运行统计",
    )
    report.para(
        "下图验证中继复用：T1 在 400 ms 占用，800 ms 应答，1200 ms 外线 HANGUP 后释放，1700 ms 新呼叫再次选择 T1，2100 ms ANSWER 后重新进入 CONNECTED。第一条外线话单从 800 ms 计到 1200 ms，时长为 400 ms。复用不是简单把占用数清零，第二次连接还必须重新写入 (0,1)↔(1,9) 的双向映射。",
    )

    h2("5.3 双向 PCM 与接路一致性")
    report.para(
        "本地 PCM 场景直接读取 sample_frame() 并调用 exchange_frame。1001 与 1002 接路后，输出方向满足 TS1=6、TS2=3；并发本地场景中两对端点同时交换，仍保持两通映射互不覆盖。外线 PCM 场景的输出满足 1001 接收 128、T1 TS9 接收 3。释放场景同时断言 owners 为空、pairs 为空，避免控制状态与实际网络不一致。",
    )
    report.table(
        ["证据文件", "实际内容", "判断"],
        [
            ("scenario_results.json", "passed=20，total=20", "所有场景通过"),
            ("metrics.json", "三次尝试、两通应答、两条中继", "资源统计一致"),
            ("cdr.json", "15 张结束话单，含成功与失败原因", "时长与原因可核对"),
            ("call_events.jsonl", "150 条事件快照", "可逐步复现状态与资源"),
            ("resource_timeline.png", "中继耗尽与复用两条阶梯曲线", "变化时刻符合场景"),
        ],
        [2500, 5000, 1912],
        caption="表 8  结果文件及交叉证据",
    )

    h2("5.4 异常与清理分析")
    report.para(
        "非法号码在 100 ms 以 INVALID 结束；自呼在 400 ms 以 SELF_CALL 结束；只摘机不拨号在 5000 ms 以 DIAL_TIMEOUT 结束；本地呼叫振铃无人应答在 10400 ms 以 NO_ANSWER 结束；振铃阶段主叫挂机得到 CALLER_CANCEL。每个失败呼叫最终都释放主叫及已预留的被叫或中继，并生成一张 duration_ms=0 的话单。",
    )
    report.para(
        "网络失败场景在接通前故意写入冲突 T 映射，使 connect_pair 返回 False。此时 ANSWER 事件不能留下半建立话路，Project 以 NETWORK_BUSY 调用 finish，释放此前已申请的双用户资源。重复采样场景在同一用户早已活动时再次收到 OFFHOOK，只更新 hook，不增加 Call。以上结果说明异常路径也经过统一清理，而不是只覆盖正常挂机。",
    )

    # 6 TDD
    h1("六 TDD与反例验证")
    h2("6.1 原子资源申请记录")
    report.table(
        ["记录字段", "内容"],
        [
            ("预期", "C1 占用 user:1002 后，C2 申请 user:1001 与 user:1002 必须整体失败，owners 保持原状。"),
            ("初始失败", "原始桩函数只抛 NotImplementedError，资源测试不能通过；朴素逐键写入还会残留 user:1001→C2。"),
            ("实现", "先校验重复键并检查全部键归属，全部通过后再统一写入；release 按 call_id 删除。"),
            ("通过命令", "python -m pytest grading/test_resources.py -q"),
            ("实际证据", "资源 6 项测试通过；相同呼叫重复申请成功，重复释放返回 0。"),
            ("提交", "本地实现提交 419d5cc；外部 PR 尚未创建。"),
        ],
        [1900, 7512],
        caption="表 9  TDD红绿记录一",
    )
    h2("6.2 中继竞争与复用记录")
    report.table(
        ["记录字段", "内容"],
        [
            ("预期", "三通出局时前两通占用 T1/T2，第三通 NO_TRUNK；释放 C1 后新呼叫重新选择 T1。"),
            ("失败风险", "按用户空闲而不检查中继会覆盖已有归属；提前返回或清空 owners 会破坏已有通话。"),
            ("实现", "按配置顺序查找首个 owner 为空或同 call_id 的中继，原子申请；finish 只释放当前呼叫。"),
            ("通过命令", "python -m pytest student_tests/test_my_case.py -q"),
            ("实际证据", "20/20 场景通过；两自拟测试共 17 个断言通过，T1 在 1200 ms 释放、1700 ms 复用。"),
            ("提交", "本地实现提交 419d5cc；自拟测试与结果已纳入仓库。"),
        ],
        [1900, 7512],
        caption="表 10  TDD红绿记录二",
    )
    h2("6.3 自拟反例")
    report.para(
        "自拟测试一在 0 ms 摘机、1000 ms 输入 1、2000 ms 输入 0，随后直接运行到结束。预期 5000 ms 时 digits=10、state=ENDED、reason=DIAL_TIMEOUT，owners 为空、1001 进入 waiting、仅有一张 0 ms 话单。如果实现错误地在每位数字后重置 DIAL，呼叫会持续更久，断言会暴露时间起点错误。",
    )
    report.para(
        "自拟测试二组合三通出局、两通 ANSWER、C1 释放和新呼叫 C4。它不仅断言 C3 为 NO_TRUNK，还检查 C1/C2 仍 CONNECTED、两对 T/S 映射存在、T1 释放后归属消失，以及 C4 再占用 T1。该用例能识别只返回正确状态但实际改动旧话路、或只在界面清零占用数的错误。",
    )

    # 7 AI
    h1("七 AI协作过程")
    h2("7.1 需求澄清")
    report.para(
        "本次先让 AI 通读整个实验文件夹中的 README、PRD、讲授 PPT、报告模板、评分脚本、场景脚本和框架源码，再整理接口与验收条件。澄清后的任务是同时完成代码、可复现结果、过程文档和正式报告。关键提示要求不得修改 grading、不得复制教师结果、不得写死 20 个场景为通过，并且每次只处理一个可验证模块。",
    )
    h2("7.2 建议与决策")
    report.para(
        "采纳“真实 Project 状态作为唯一业务源”的结构；路由和资源配置驱动；资源池整体成功或整体失败；本地被叫和中继在振铃阶段预留；超时按代次过滤；释放集中且幂等。报告排版沿用课程模板的 A4 页面、页眉页脚、宋体正文和蓝色表头，但把单个占位表格改为普通段落、流程图与数据表，以提高长报告的可读性。",
    )
    report.para(
        "未采纳直接复制 examples/teacher_results、删除旧超时事件、用界面字段代替交换表、只在挂机时把 hooks 改为 0、或通过测试特判满足预期结果。这些做法会让云端的重新运行、话单和 PCM 证据不一致，也会掩盖真实资源泄漏。",
    )
    h2("7.3 实际失败与修复")
    report.para(
        "第一次完整实现运行全部场景只得到 10/20。失败日志显示 1002 在被叫应答时被创建成新的 C2，并立即以 USER_BUSY 结束。根因是 OFFHOOK 分支先判断用户是否已有活动呼叫，而没有先识别该用户是本振铃呼叫的被叫。修复后先查找 c.callee=user 且本地 RINGING 的呼叫并执行 answer；若用户已参与其他活动呼叫，则只更新 hook。重跑恢复到 20/20。",
    )
    report.para(
        "运行环境没有安装 pytest，且在线安装被网络策略阻止。代码验证使用标准库兼容运行器执行评分测试函数，并用最小 pytest.raises 兼容上下文覆盖异常断言；最终本地 51 项结构与代码检查通过、0 项失败。标准评分环境仍使用 pytest grading student_tests -q 复核。",
    )

    # 8 Acceptance
    h1("八 验收与局限")
    h2("8.1 验收对照")
    report.table(
        ["验收项目", "预期", "实际", "结论"],
        [
            ("路由", "动态号码、最长前缀、非法判断", "路由测试全部通过", "通过"),
            ("资源", "失败原子、按归属释放", "资源测试全部通过", "通过"),
            ("接续", "本地/外线双向建路", "PCM 与 pairs 一致", "通过"),
            ("话单", "应答起算、未应答应为 0", "800/1200→400 ms", "通过"),
            ("场景", "20/20 且文件可复现", "20/20，重跑一致", "通过"),
            ("文档", "五份章节与证据完整", "本地 51 项检查通过", "通过"),
            ("远程提交", "PR 与 commit", "main 分支本地提交 419d5cc", "PR 尚未创建"),
        ],
        [1500, 3000, 3400, 1512],
        caption="表 11  实验验收对照",
    )
    h2("8.2 模型局限")
    report.para(
        "本模型使用整数毫秒逻辑时钟和串行事件队列，不模拟真实线路抖动、信令重传、时钟漂移、媒体编码和多核并发。网络拒绝通过注入 T 映射冲突实现，不代表实际物理链路故障。T/S 网络固定为 2 条链路、32 时隙和单帧缓存，支持当前教学规模，但不包含多级交换、时钟同步、集中维护和复杂故障恢复。",
    )
    report.para(
        "话单只统计从应答到结束的保持时间，没有费率、账单周期、批价和欠费控制。当前仓库分支为 main，本地实现提交为 419d5cc，远程 origin 指向个人 Fork；外部 PR、Actions 评分和 PR 链接尚未生成。这是交付边界，报告不把本地提交误报为远程提交。",
    )
    h2("8.3 可扩展方向")
    report.para(
        "后续可增加更多分机与多级 T/S 网络，加入呼叫排队、会议、转移、前转、权限和号码变更等业务；把逻辑时钟替换为可暂停的仿真调度器，加入信令状态图与故障告警；对话单增加费率、结算和查询接口；在操作台中增加事件注入、逐步回放和一致性检查视图。扩展时必须继续坚持资源原子性、统一释放和真实 PCM 验证。",
    )

    # 9 Conclusion
    h1("九 结论")
    report.para(
        "本次实验完成了小型数字程控交换机的核心链路：配置驱动的号码分析能够区分本地、出局、自呼和非法号码；原子资源池与中继选择能够在并发和资源耗尽时保持已有呼叫；状态机通过真实摘机和外线事件推进；双向 T/S 映射能够交换 PCM 字节并在释放后恢复空闲码；话单与统计能够从同一运行状态给出可核对结果。",
    )
    report.para(
        "20 个场景全部通过，说明正常接续、并发、异常清理和资源复用形成了闭环。实验中最值得保留的检查方法是同时核对 Call 状态、owners、T/S 映射、PCM 输出和话单，而不是只观察一个字段。只有这五类证据一致，才能说明交换机真正建立并释放了话路。",
    )

    h1("附录 结果文件清单")
    report.table(
        ["文件", "内容"],
        [
            ("results/scenario_results.json", "20 个场景逐项 passed 与总通过数"),
            ("results/call_events.jsonl", "150 条事件、用户状态、呼叫、资源、T/S 与统计快照"),
            ("results/cdr.json", "15 张成功或失败结束话单"),
            ("results/metrics.json", "中继耗尽场景的完整统计"),
            ("results/resource_timeline.png", "中继耗尽与释放复用资源阶梯图"),
            ("SPEC.md / PLAN.md", "用户场景、范围约束、任务依赖与阶段验收"),
            ("REPORT.md / AI_LOG.md", "原理分析、运行分析、反例、限制及真实协作记录"),
            ("ACCEPTANCE.md", "预期、实际、失败、通过、命令与提交状态"),
        ],
        [3000, 6412],
        caption="表 12  最终交付文件及内容",
    )
    report.para(
        "提交前检查：姓名与学号已核对；四个任务源码已完成；五个结果文件已由本项目生成；两个自拟测试共 17 个断言已通过；五份 Markdown 文档结构完整；main 分支本地提交 419d5cc 已生成，外部 PR 尚未创建。",
        size=18,
        before=40,
        after=0,
        line=240,
    )


def build_document_xml():
    report = ReportBuilder()
    build_content(report)
    report.section_properties()
    document = node("w:document")
    document.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    document.append(report.body)
    return ET.tostring(document, encoding="utf-8", xml_declaration=True), report.media


def patch_relationships(raw: bytes, media):
    root = ET.fromstring(raw)
    for rid, (target, _path) in media.items():
        rel = ET.SubElement(root, f"{{{PKG_REL_NS}}}Relationship")
        rel.set("Id", rid)
        rel.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image")
        rel.set("Target", target.replace("word/", ""))
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def patch_content_types(raw: bytes):
    root = ET.fromstring(raw)
    has_png = any(
        child.get("Extension", "").lower() == "png"
        for child in root.findall(f"{{{CT_NS}}}Default")
    )
    if not has_png:
        default = ET.Element(f"{{{CT_NS}}}Default")
        default.set("Extension", "png")
        default.set("ContentType", "image/png")
        root.insert(0, default)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def patch_core_properties(raw: bytes):
    root = ET.fromstring(raw)
    values = {
        f"{{{DC_NS}}}title": "现代交换原理实验四报告 小型数字程控交换机综合项目",
        f"{{{DC_NS}}}subject": "现代交换原理实验四",
        f"{{{DC_NS}}}creator": "郭梦真",
        f"{{{CP_NS}}}lastModifiedBy": "郭梦真",
        f"{{{DC_NS}}}description": "小型数字程控交换机综合项目实验报告",
    }
    for tag, value in values.items():
        element = root.find(tag)
        if element is None:
            element = ET.SubElement(root, tag)
        element.text = value
    modified = root.find(f"{{{DCTERMS_NS}}}modified")
    if modified is not None:
        modified.text = "2026-12-10T00:00:00Z"
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def validate_package():
    with zipfile.ZipFile(OUTPUT) as z:
        bad = z.testzip()
        if bad:
            raise RuntimeError(f"corrupt package member: {bad}")
        root = ET.fromstring(z.read("word/document.xml"))
        text = "".join(t.text or "" for t in root.iter(q("w:t")))
        if any(token in text for token in ("【请填写】", "TODO", "待填写")):
            raise RuntimeError("placeholder text remains")
        if "20/20" not in text or "NO_TRUNK" not in text:
            raise RuntimeError("required result evidence is missing")
        print(f"document characters: {len(text)}")
        print(f"paragraphs: {len(root.findall('.//' + q('w:p')))}")
        print(f"tables: {len(root.findall('.//' + q('w:tbl')))}")
        print(f"images: {len(root.findall('.//' + q('w:drawing')))}")


def main():
    expected_hash = "f05b11ba750d02361225f372ae9e55d3baad7f422b7cc832be19af26c19d9b47"
    if hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() != expected_hash:
        raise RuntimeError("reference template changed")
    document_xml, media = build_document_xml()
    replacements = {
        "word/document.xml": document_xml,
        "docProps/core.xml": None,
        "word/_rels/document.xml.rels": None,
        "[Content_Types].xml": None,
    }
    with zipfile.ZipFile(TEMPLATE) as src, zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            raw = src.read(item.filename)
            if item.filename == "word/document.xml":
                raw = document_xml
            elif item.filename == "word/_rels/document.xml.rels":
                raw = patch_relationships(raw, media)
            elif item.filename == "[Content_Types].xml":
                raw = patch_content_types(raw)
            elif item.filename == "docProps/core.xml":
                raw = patch_core_properties(raw)
            dst.writestr(item, raw)
        for rid, (target, path) in media.items():
            dst.writestr(target, path.read_bytes())
    print(OUTPUT)
    validate_package()


if __name__ == "__main__":
    main()
