"""Fill the retained course report template without changing its layout.

The builder edits only word/document.xml, the document image relationships,
[Content_Types].xml and adds three media files. All other template package
parts are copied byte-for-byte.
"""
from __future__ import annotations

import copy
import hashlib
import pathlib
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image


ROOT = pathlib.Path(__file__).resolve().parents[1]
TEMPLATE = next(p for p in (ROOT / "materials").glob("*.docx") if "PRD" not in p.name)
OUTPUT = ROOT / "实验四报告_郭梦真_2024280011.docx"
ASSETS = ROOT / "report_assets"
RESULTS = ROOT / "results"

EXPECTED_TEMPLATE_SHA256 = "da6cce115e4319f34d8336755fd0e02e6da57a4bc0ee867fb5b6cc9bbde7afba"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

for prefix, uri in {
    "w": W_NS,
    "r": R_NS,
    "wp": WP_NS,
    "a": A_NS,
    "pic": PIC_NS,
}.items():
    ET.register_namespace(prefix, uri)


def q(name: str) -> str:
    prefix, local = name.split(":", 1)
    uri = {"w": W_NS, "r": R_NS, "wp": WP_NS, "a": A_NS, "pic": PIC_NS}[prefix]
    return f"{{{uri}}}{local}"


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


def set_run_font(rpr, *, font="宋体", size=21, color="222222", bold=False, italic=False):
    sub(
        rpr,
        "w:rFonts",
        {"w:ascii": font, "w:hAnsi": font, "w:eastAsia": font, "w:cs": font},
    )
    if bold:
        sub(rpr, "w:b")
        sub(rpr, "w:bCs")
    if italic:
        sub(rpr, "w:i")
        sub(rpr, "w:iCs")
    sub(rpr, "w:color", {"w:val": color})
    sub(rpr, "w:sz", {"w:val": str(size)})
    sub(rpr, "w:szCs", {"w:val": str(size)})


def make_run(
    text,
    *,
    bold=False,
    italic=False,
    font="宋体",
    size=21,
    color="222222",
):
    run = node("w:r")
    rpr = sub(run, "w:rPr")
    set_run_font(rpr, font=font, size=size, color=color, bold=bold, italic=italic)
    text_node = sub(run, "w:t", text=str(text))
    if str(text)[:1].isspace() or str(text)[-1:].isspace():
        text_node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return run


def paragraph(
    parts,
    *,
    align=None,
    before=0,
    after=80,
    line=276,
    hanging=None,
    keep_next=False,
):
    p = node("w:p")
    ppr = sub(p, "w:pPr")
    sub(ppr, "w:pStyle", {"w:val": "Normal"})
    if keep_next:
        sub(ppr, "w:keepNext")
    sub(
        ppr,
        "w:spacing",
        {"w:before": str(before), "w:after": str(after), "w:line": str(line), "w:lineRule": "auto"},
    )
    if align:
        sub(ppr, "w:jc", {"w:val": align})
    if hanging:
        sub(ppr, "w:ind", {"w:left": str(hanging), "w:hanging": "240"})
    if isinstance(parts, str):
        parts = [(parts, False, "宋体", 21, "222222")]
    for text, bold, font, size, color in parts:
        p.append(make_run(text, bold=bold, font=font, size=size, color=color))
    return p


def plain(text):
    return paragraph(text)


def labelled(label, text):
    return paragraph(
        [
            (f"{label}：", True, "宋体", 21, "222222"),
            (text, False, "宋体", 21, "222222"),
        ]
    )


def bullet(text, level=0):
    return paragraph(
        [
            ("• " if level == 0 else "– ", False, "宋体", 21, "222222"),
            (text, False, "宋体", 21, "222222"),
        ],
        hanging=420 + level * 300,
        after=55,
    )


def command(text):
    return paragraph(
        [(text, False, "Consolas", 18, "1F2933")],
        after=45,
        line=240,
        hanging=360,
    )


def image_paragraph(path: pathlib.Path, rid: str, doc_pr_id: int, width_in=5.8, alt=""):
    with Image.open(path) as im:
        px_width, px_height = im.size
    width_emu = int(width_in * 914400)
    height_emu = int(width_emu * px_height / px_width)
    p = node("w:p")
    ppr = sub(p, "w:pPr")
    sub(ppr, "w:pStyle", {"w:val": "Normal"})
    sub(ppr, "w:keepNext")
    sub(ppr, "w:spacing", {"w:before": "60", "w:after": "40"})
    sub(ppr, "w:jc", {"w:val": "center"})
    run = sub(p, "w:r")
    drawing = sub(run, "w:drawing")
    inline = sub(
        drawing,
        "wp:inline",
        {"distT": "0", "distB": "0", "distL": "0", "distR": "0"},
    )
    sub(inline, "wp:extent", {"cx": str(width_emu), "cy": str(height_emu)})
    sub(inline, "wp:effectExtent", {"l": "0", "t": "0", "r": "0", "b": "0"})
    sub(
        inline,
        "wp:docPr",
        {"id": str(doc_pr_id), "name": f"Figure {doc_pr_id}", "descr": alt},
    )
    frame_pr = sub(inline, "wp:cNvGraphicFramePr")
    sub(frame_pr, "a:graphicFrameLocks", {"noChangeAspect": "1"})
    graphic = sub(inline, "a:graphic")
    data = sub(graphic, "a:graphicData", {"uri": PIC_NS})
    pic = sub(data, "pic:pic")
    nv = sub(pic, "pic:nvPicPr")
    sub(nv, "pic:cNvPr", {"id": "0", "name": path.name, "descr": alt})
    lock = sub(nv, "pic:cNvPicPr")
    sub(lock, "a:picLocks", {"noChangeAspect": "1", "noChangeArrowheads": "1"})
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
    return p


class TemplateFiller:
    def __init__(self, document_root):
        self.root = document_root
        self.body = document_root.find(q("w:body"))
        self.tables = self.body.findall(q("w:tbl"))
        self.media = {}
        self.next_doc_pr = 1

    def set_cell_blocks(self, cell, blocks):
        for child in list(cell):
            if child.tag != q("w:tcPr"):
                cell.remove(child)
        for block in blocks:
            cell.append(block)

    def replace_single_cell_table(self, table_index, chunks):
        table = self.tables[table_index]
        original_row = table.find(q("w:tr"))
        original_cell = original_row.find(q("w:tc"))
        template_cell_pr = original_cell.find(q("w:tcPr"))
        for row in list(table.findall(q("w:tr"))):
            table.remove(row)
        for chunk in chunks:
            tr = sub(table, "w:tr")
            trpr = sub(tr, "w:trPr")
            sub(trpr, "w:cantSplit")
            tc = sub(tr, "w:tc")
            tc.append(copy.deepcopy(template_cell_pr))
            self.set_cell_blocks(tc, chunk)

    def replace_table_cell(self, table_index, row_index, blocks, column_index=1):
        row = self.tables[table_index].findall(q("w:tr"))[row_index]
        cell = row.findall(q("w:tc"))[column_index]
        self.set_cell_blocks(cell, blocks)

    def add_image_rel(self, rid, path, media_number):
        target = f"word/media/report_image{media_number}.png"
        self.media[rid] = (target, path)

    def add_image(self, cell, path, rid, caption, alt, width_in=5.8):
        cell.append(image_paragraph(path, rid, self.next_doc_pr, width_in, alt))
        self.next_doc_pr += 1
        cell.append(
            paragraph(
                [(caption, False, "宋体", 18, "4B5563")],
                align="center",
                after=80,
                line=240,
            )
        )


def fill_metadata(filler):
    values = {
        1: "郭梦真",
        2: "2024280011",
        3: "24级电信05班",
        5: "15890693622",
        6: "尚未创建 PR",
        7: "0bf22fc",
    }
    table = filler.tables[0]
    for row_index, value in values.items():
        cell = table.findall(q("w:tr"))[row_index].findall(q("w:tc"))[1]
        filler.set_cell_blocks(cell, [plain(value)])


def fill_user_plan(filler):
    filler.replace_single_cell_table(
        1,
        [
            [
                labelled(
                    "目标用户",
                    "本报告面向现代交换原理课程学生与任课教师。学生通过场景脚本或浏览器操作台完成分机和中继呼叫，教师通过自动评分、事件日志、双向 PCM、话单和资源图核验真实运行结果。",
                ),
                labelled(
                    "主要场景",
                    "系统需要支持本地呼入呼出、外线应答与释放、主叫取消、被叫挂机、被叫忙、中继耗尽、中继复用、非法号码、自呼、收号超时、无人应答、网络拒绝、重复采样和不存在路由组。所有场景都必须调用同一 Project 实例，不能把场景结果预先写成通过。",
                ),
                labelled(
                    "使用方式",
                    "主叫摘机后逐位拨号，号码完整时申请被叫用户或中继资源，被叫摘机或模拟外线 ANSWER 后建立双向话路。挂机、超时和失败统一结束呼叫并生成话单。浏览器操作台只负责发出事件和显示快照，逻辑时钟与资源归属由后端维护。",
                ),
            ],
            [
                labelled(
                    "功能范围",
                    "本次实现范围包括：1. 号码分析和最长前缀出局路由；2. 用户与中继资源的原子申请和按 call_id 释放；3. COLLECTING、RINGING、CONNECTED、ENDED 状态机；4. 本地与外线双向 T/S 映射；5. DIAL、RING 两阶段定时器和代次过滤；6. 话单、接通率、活动呼叫和资源统计。",
                ),
                labelled(
                    "实验约束",
                    "8 个本地分机使用链路 0 的 TS1 至 TS8，T1、T2 分别使用链路 1 的 TS9、TS10。TS0、TS16 保留；业务时隙空闲输出 0xD5。时间使用非负整数毫秒，同一毫秒按入队顺序处理。系统不接真实电话网，不要求 SIP、音频编码、麦克风、线程或云端部署。",
                ),
                bullet("号码表和路由表必须由参数读取，不能假定号码一定是 1001 或 9001。"),
                bullet("资源申请失败时必须整体回滚，不能留下部分 owners。"),
                bullet("旧定时器必须由 token、timer_kind 和当前状态共同过滤。"),
                bullet("结束呼叫只能写一张话单；仍在摘机的本地用户进入 WAIT_ONHOOK。"),
            ],
            [
                labelled(
                    "场景清单一",
                    "local_pcm 验证本地双向字节交换；local_release 与 peer_release 分别验证主叫、被叫挂机释放；duplicate_release 验证重复 finish 只写一张话单；wait_onhook 验证仍摘机用户等待；stale_timer 验证旧 DIAL 不影响振铃/通话；concurrent_local 验证两通本地呼叫；busy_preserves 验证忙线不破坏原通话；trunk_pcm 验证本地与 T1 双向字节。",
                ),
                labelled(
                    "场景清单二",
                    "trunk_release 验证外线挂机释放；trunk_reuse 验证 T1 释放后重新分配；trunk_exhaustion 验证第三通 NO_TRUNK；invalid、self_call、dial_timeout、no_answer、cancel_ringing 分别覆盖非法号码、自呼、收号超时、无人应答和振铃取消；network_failure、duplicate_sample、no_route 分别覆盖交换映射冲突、重复摘机和不存在路由组。",
                ),
            ],
            [
                labelled(
                    "端点映射",
                    "1001 至 1008 分别绑定链路 0 的 TS1 至 TS8；T1、T2 绑定链路 1 的 TS9、TS10。该布局让本地用户与中继处于不同链路，便于演示 T 交换的时隙搬移和 S 交换的链路选择，同时留出 TS0、TS16 两个保留时隙用于核对透传行为。",
                ),
                labelled(
                    "证据链",
                    "一次成功运行同时保留五类证据：scenario_results.json 证明场景结果；call_events.jsonl 证明逐事件状态与资源；cdr.json 证明话单；metrics.json 证明统计；resource_timeline.png 证明中继占用随时间的变化。任何一类证据与其余四类不一致，都不能判定整机通过。",
                ),
            ],
            [
                labelled(
                    "操作流程",
                    "正常本地通话由主叫摘机、逐位输入被测号码、被叫真实摘机、双方通话和挂机释放组成；外线通话由主叫拨出局号码、在该 Call 行发送 ANSWER、双方通话和 HANGUP 组成。操作台每次操作都提交到同一个 Project，不使用前端临时推断的呼叫状态。",
                ),
                labelled(
                    "成功判定",
                    "状态显示 CONNECTED 只是必要条件。还必须确认对应资源仍归属该 call_id、pairs 中存在双向端点、exchange_frame 输出符合预期字节，结束时有且仅有一张相应话单。五项证据共同成立，才把该场景判定为通过。",
                ),
            ],
        ],
    )


def fill_module_plan(filler):
    filler.replace_single_cell_table(
        2,
        [
            [
                labelled(
                    "模块分工",
                    "routing.py 负责号码分析；resources.py 负责资源归属；project.py 串联事件、状态、资源和交换话路；records.py 负责话单与统计。kernel.py 提供确定性事件队列、Call 对象和快照；switch_*.py 由课程框架提供，根据控制表执行 PCM 搬运。",
                ),
                bullet("resolve(digits, caller, users, routes)：返回 INCOMPLETE、INVALID、SELF_CALL、LOCAL 或 TRUNK。"),
                bullet("ResourcePool.acquire/release：按 user:1001、trunk:T1 等资源键管理归属。"),
                bullet("Project.handle/dial/answer/finish：完成摘机、拨号、应答、挂机、超时和统一清理。"),
                bullet("make_record/summarize：生成可序列化话单并汇总运行指标。"),
            ],
            [
                labelled(
                    "先后依赖",
                    "号码分析先于资源申请，因为分析结果决定目标键是 user:目标还是 trunk:中继。资源池先于呼叫控制，因为振铃前必须完成原子预留。状态机先于话单，因为只有 ENDED、answer_ms 和 end_ms 确定后才能计算时长。T/S 接路成功后才能记录应答时间。",
                ),
                labelled(
                    "实施顺序",
                    "第一阶段完成路由和资源并运行独立测试；第二阶段完成本地/外线各一通真实接通；第三阶段补齐释放、异常、话单和统计；第四阶段运行 20 个确定性场景并生成五个结果文件；最后增加自拟反例、过程文档和本报告。",
                ),
                command("python -m pytest grading/test_routing.py grading/test_resources.py -q"),
                command("python -m src.run_experiment"),
            ],
            [
                labelled(
                    "关键决策一",
                    "完整本地号码优先于出局路由。完整出局号码必须同时满足“号码长度等于 route.length”和“号码以 route.prefix 开头”，多个候选按前缀长度取最长。空串、合法前缀和部分本地号码返回 INCOMPLETE；非 ASCII 数字、超长号码和无法继续匹配的号码返回 INVALID。",
                ),
                labelled(
                    "关键决策二",
                    "本地被叫和出局中继都在 RINGING 阶段预留。资源池先检查全部键再统一写入，因此忙线或中继耗尽不会破坏旧呼叫。finish 作为唯一释放入口，首次调用断开话路、释放资源、取消计时、标记 ENDED 并写话单；再次调用直接返回。",
                ),
                labelled(
                    "关键决策三",
                    "超时事件不删除，而是保留日志并用 token、timer_kind、state 三重校验。这样可以证明旧 DIAL 到达时虽然没有动作，但事件确实被系统按规则忽略，而不是通过丢弃事件制造正确结果。",
                ),
            ],
        ],
    )


def fill_acceptance_plan(filler):
    filler.replace_single_cell_table(
        3,
        [
            [
                labelled(
                    "分层验收",
                    "路由层检查完整本地号码、自身呼叫、非法字符、可继续收号、默认出局和最长前缀；资源层检查重复键、同呼叫重复申请、跨呼叫冲突、按归属释放和重复释放；记录层检查未应答时长为 0、0 ms 应答应有效、接通率分母和活动呼叫统计。",
                ),
                labelled(
                    "整机验收",
                    "本地通话必须完成真实双向 PCM 交换并在挂机后清空 pairs；外线通话必须占用 T1/T2 并交换 128 与 3；中继耗尽时第三通得到 NO_TRUNK，但前两通保持活动。旧定时器、重复采样、忙线和网络拒绝不得改变无关呼叫。",
                ),
            ],
            [
                labelled(
                    "结果文件",
                    "运行 python -m src.run_experiment 必须得到 20/20，并生成 scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png。重新运行后 JSON 与日志必须一致，不能复制 examples/teacher_results 代替。",
                ),
                labelled(
                    "量化标准",
                    "中继耗尽统计必须为 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、duration_ms=0，reasons 仅含 NO_TRUNK:1。本地首通话单为 800 ms 应答、1200 ms 结束、400 ms 时长。释放后对应业务时隙输出 0xD5。",
                ),
                command("python -m pytest grading student_tests -q"),
                command("python -m src.run_experiment"),
            ],
        ],
    )


def fill_architecture(filler):
    cell = node("w:tc")
    tcpr = sub(cell, "w:tcPr")
    sub(tcpr, "w:tcW", {"w:w": "9412", "w:type": "dxa"})
    filler.add_image(
        cell,
        ASSETS / "system_flow.png",
        "rId11",
        "图 1  用户事件、Project 呼叫控制、资源模块与 T/S 交换网络的关系",
        "系统由用户事件进入Project呼叫控制，调用号码路由与资源池，经过T/S交换网络后输出运行证据。",
        5.85,
    )
    filler.add_image_rel("rId11", ASSETS / "system_flow.png", 1)
    cell.append(
        labelled(
            "数据流说明",
            "浏览器或场景脚本产生 OFFHOOK、DIGIT、ONHOOK、ANSWER、HANGUP、TIMEOUT 事件，Kernel 按逻辑时间进入队列。Project 在摘机时创建 Call 并占用主叫；拨号时调用 Routing；号码完整后调用 ResourcePool；应答时调用 connect_pair；结束时调用 finish。每一步快照同时保存 calls、hooks、waiting、owners、T/S 表和统计。",
        )
    )
    cell.append(
        labelled(
            "控制与数据分离",
            "Routing、ResourcePool 和 Project 属于控制面，负责决定某通呼叫是否允许进入下一阶段；switch_t_switch.py、switch_s_switch.py 与 switch_connections.py 属于数据面，只根据控制表搬运 PCM 字节。控制面判断 CONNECTED 后，数据面仍可能因映射冲突拒绝接路，因此 answer 必须检查 connect_pair 的返回值，不能只看号码和资源是否可用。",
        )
    )
    cell.append(
        labelled(
            "双向接路",
            "本地通话在同一链路内交换两个时隙；外线通话则在链路 0 与链路 1 之间交换。connect_pair 在写入前检查两个方向的 T、S 目标是否空闲，只有全部方向可用才一次写入。断话时同一 call_id 用于删除两端 pairs 与映射，避免只拆除一个方向。",
        )
    )
    cell.append(
        labelled(
            "事件顺序",
            "Kernel 使用堆队列按 time_ms 排序，同一毫秒再用递增序号保持入队顺序。数字先于收号截止时有效，超时先于随后数字时结束呼叫。该规则保证同一输入序列每次得到相同 calls、owners、pairs 与话单，不使用真实线程竞争。",
        )
    )
    cell.append(
        labelled(
            "快照证据",
            "每次事件处理完成后，snapshot 同时记录 calls、hooks、waiting、owners、t_maps、s_map、pairs、records 和 stats。因而可以从任意时刻回答三个问题：呼叫正在哪个状态；资源归谁；PCM 是否已经接路。这也使失败定位不再依赖界面截图。",
        )
    )
    blocks = [child for child in list(cell) if child.tag != q("w:tcPr")]
    filler.replace_single_cell_table(4, [blocks])


def fill_principles(filler):
    first = [
        labelled(
            "原子资源申请",
            "acquire 先把 keys 转为列表，检查是否有重复键；随后遍历全部资源键，只要任一键被其他 call_id 占用就立即返回 False，整个 owners 保持原状。全部可用后才统一写入当前 call_id。例如 C1 已占用 user:1002，C2 同时申请 user:1001 和 user:1002 时必须整体失败，不能留下 user:1001→C2。",
        ),
        labelled(
            "中继耗尽",
            "出局号码在振铃前按 T1、T2 的配置顺序查找首个 owner 为空或同 call_id 的中继。两通出局呼叫分别占用 T1、T2 后，第三通没有可用中继，以 NO_TRUNK 结束，只释放自己的主叫资源，不修改前两通的 resources 或 pairs。",
        ),
        labelled(
            "等待挂机",
            "本地用户挂机后主叫通话结束，但仍保持摘机状态的对端不能立刻重新使用。finish 将对应用户加入 waiting；只有收到真实 ONHOOK 才从 waiting 删除。不得为了实现复用而强行把用户 hooks 改成 0，否则会丢失真实硬件状态。",
        ),
        labelled(
            "过期定时器",
            "每次 arm 增加 token，并把 timer_kind 记录为 DIAL 或 RING。超时事件携带旧 token 和类型。只有 token 等于当前代次、timer_kind 与事件 value 相同、当前 state 仍匹配时才结束呼叫。本地号码在 400 ms 完整后 token 已推进到 RING 代次，5000 ms 的旧 DIAL 只保留日志，不改变 CONNECTED/RINGING 状态。",
        ),
    ]
    cell2 = node("w:tc")
    tcpr2 = sub(cell2, "w:tcPr")
    sub(tcpr2, "w:tcW", {"w:w": "9412", "w:type": "dxa"})
    filler.add_image(
        cell2,
        ASSETS / "call_state_machine.png",
        "rId12",
        "图 2  呼叫状态迁移、失败出口与定时器过滤",
        "呼叫从收号进入振铃、通话和结束，收号超时、无人应答、取消和网络失败均进入结束并生成话单。",
        5.75,
    )
    filler.add_image_rel("rId12", ASSETS / "call_state_machine.png", 2)
    cell2.append(
        labelled(
            "状态解释",
            "COLLECTING 只负责收号；RINGING 表示资源已预留但话路尚未建立；CONNECTED 必须同时满足 connect_pair 成功、answer_ms 已记录和双向映射存在；ENDED 标志清理完成且话单已写入。网络拒绝和资源冲突都是明确结束原因。",
        )
    )
    blocks2 = [child for child in list(cell2) if child.tag != q("w:tcPr")]
    filler.replace_single_cell_table(5, [first, blocks2])


def fill_hand_calculation(filler):
    filler.replace_single_cell_table(
        6,
        [
            [
                labelled(
                    "1001 与 1002 本地交换",
                    "输入帧 0 的样例公式为 value(link,slot)=101×link+3×slot+17×frame_id。本地 1001 为 (0,1)，1002 为 (0,2)，因此输入 TS1=0×101+1×3=3，输入 TS2=6。接路后正向把 TS1 搬到 TS2，反向把 TS2 搬到 TS1，输出 TS1=6、TS2=3。",
                ),
                labelled(
                    "1001 与 T1 双向交换",
                    "1001 的端点为 (0,1)，T1 为 (1,9)。正向执行 T(link0,dst9←src1) 与 S(link1,TS9←link0)，所以 T1 输入 TS9=101+9×3=128，接通后 1001 接收到 128，T1 接收到 1001 的样值 3。反向控制为 T(link1,dst1←src9) 与 S(link0,TS1←link1)。",
                ),
                labelled(
                    "帧缓存与释放",
                    "输入帧 k 的结果在输出帧 k+1 可用，TS0、TS16 原样透传。挂机时 disconnect_pair 删除两个方向的 T 映射和 S 映射；没有业务控制的时隙输出空闲码 0xD5。若 Call 状态已结束但映射仍存在，就说明释放逻辑不完整。",
                ),
                labelled(
                    "话单手算",
                    "0 ms 主叫摘机，800 ms 被叫应答，1200 ms 结束。计费时长从应答开始，duration_ms=end_ms−answer_ms=1200−800=400 ms。若无人应答，则 answer_ms=null，duration_ms=0；若 answer_ms=0，仍应使用 0 ms 应答分支，计算 end_ms−0。",
                ),
            ]
        ],
    )


def fill_resource_figure(filler):
    cell = node("w:tc")
    tcpr = sub(cell, "w:tcPr")
    sub(tcpr, "w:tcW", {"w:w": "9412", "w:type": "dxa"})
    filler.add_image(
        cell,
        RESULTS / "resource_timeline.png",
        "rId13",
        "图 3  本人运行生成的中继耗尽与释放复用资源阶梯图",
        "上图显示两通出局呼叫在400毫秒占满两条中继，下图显示T1在1200毫秒释放并在1700毫秒重新使用。",
        5.8,
    )
    filler.add_image_rel("rId13", RESULTS / "resource_timeline.png", 3)
    cell.append(
        labelled(
            "读图要点",
            "上图在 400 ms 前两通号码收全后占用数由 0 跳到 2，第三通同时以 NO_TRUNK 结束；800 ms 应答不增加中继数，因为资源已在振铃阶段预留。下图在 400 ms 占用 T1，1200 ms 外线挂机后降为 0，1700 ms 新呼叫再次占用 T1，证明中继释放后可复用。",
        )
    )
    blocks = [child for child in list(cell) if child.tag != q("w:tcPr")]
    filler.replace_single_cell_table(7, [blocks])


def fill_actual_values(filler):
    values = [
        ("通过 20/20；scenario_results.json 中 passed=20、total=20。", 1),
        ("attempts=3；answered=2；active=2；trunks_used=2；answer_rate=2/3；完成 1 张 NO_TRUNK 话单。", 2),
        ("本地首通：answer_ms=800、end_ms=1200、duration_ms=400、NORMAL_CLEAR；外线复用首通时长同为 400 ms。", 3),
        ("本地输出 TS1=6、TS2=3；外线 1001 接收 128、T1 接收 3；释放后 owners/pairs 为空，业务输出 0xD5。", 4),
    ]
    for value, row in values:
        filler.replace_table_cell(8, row, [plain(value)])


def fill_graph_analysis(filler):
    filler.replace_single_cell_table(
        9,
        [
            [
                plain(
                    "资源占用曲线与呼叫状态是两条相关但不同的记录。中继在号码完整并开始振铃时就占用，所以上图在 400 ms 跳升；800 ms 两通呼叫进入 CONNECTED 只改变 Call 状态和 T/S 映射，不会再次增加中继计数。"
                ),
                plain(
                    "trunk_reuse 场景在 1200 ms 收到外线 HANGUP，finish 释放 C1 的用户与 T1 资源、删除双向话路并写入 400 ms 话单，占用曲线立即降为 0。1300 ms 新呼叫摘机，1700 ms 号码完整后重新选择最早的 T1，2100 ms ANSWER 后再次建立 (0,1)↔(1,9)。"
                ),
                plain(
                    "因此图中的 0、1、0、1 不是只修改统计数字，而是分别对应空闲、C1 振铃/通话、C1 释放、C2 占用四个真实阶段。结合 call_events.jsonl 的 owners、pairs 和 t_maps 快照，可以逐时刻复现这一过程。"
                ),
            ]
        ],
    )


def fill_tdd_one(filler):
    filler.replace_single_cell_table(
        10,
        [
            [
                labelled(
                    "功能与预期",
                    "资源池申请必须原子完成。C1 已占用 user:1002 时，C2 申请 user:1001 和 user:1002 应返回 False，owners 仍只能包含 user:1002→C1；重复键应抛出 ValueError 且不写入任何键。",
                ),
                labelled(
                    "首次失败",
                    "原始桩函数只抛出 NotImplementedError，测试无法通过。朴素逐键写入还可能先写入 user:1001→C2，再发现 user:1002 已占用，导致失败申请残留部分资源，这是本记录重点防止的缺陷。",
                ),
                labelled(
                    "实现修改",
                    "acquire 先校验重复键，再检查全部键的 owner。只要存在其他 call_id 占用就返回 False；全部通过后才统一写入。相同 call_id 重复申请允许成功，release 只删除 owner 等于该 call_id 的键。",
                ),
                command("python -m pytest grading/test_resources.py -q"),
                labelled(
                    "通过证据",
                    "资源测试 6 项通过；原子失败后 owners 保持原状，相同呼叫重复申请成功，重复释放返回 0。本地兼容运行器同样 6 项通过。提交编号：0bf22fc。",
                ),
            ]
        ],
    )


def fill_tdd_two(filler):
    filler.replace_single_cell_table(
        11,
        [
            [
                labelled(
                    "功能与预期",
                    "三通同时出局时，前两通分别占用 T1、T2，第三通以 NO_TRUNK 结束；两通 ANSWER 后旧呼叫仍保持 CONNECTED 和两对 T/S 映射。释放 C1 后 T1 及话路消失，新呼叫必须重新使用 T1。",
                ),
                labelled(
                    "首次失败",
                    "若只按用户空闲判断而不检查中继，第三通会覆盖已有归属；若 finish 清空整个 owners，则会破坏另一通通话。首次完整实现的失败实际出现在本地被叫应答：1002 的 OFFHOOK 被误创建为新呼叫 C2，首次整机运行只有 10/20。",
                ),
            ],
            [
                labelled(
                    "定位与修改",
                    "日志显示应答应本应推进 C1，却出现 USER_BUSY 的 C2。OFFHOOK 分支改为先查找 callee=user 的本地 RINGING 呼叫并调用 answer；若用户已参与其他活动呼叫，只更新 hook。修复后重跑为 20/20。",
                ),
                command("python -m pytest student_tests/test_my_case.py -q"),
                labelled(
                    "通过证据",
                    "20/20 场景通过；两通旧呼叫保持活动；T1 在 1200 ms 释放、1700 ms 复用，C4 在 2100 ms 应答。自拟中继测试全部断言通过。提交编号：0bf22fc。",
                ),
            ]
        ],
    )


def fill_self_tests(filler):
    filler.replace_single_cell_table(
        12,
        [
            [
                labelled(
                    "自拟测试一：收号总超时",
                    "0 ms 摘机，1000 ms 输入 1，2000 ms 输入 0，不补全号码。断言 5000 ms 时 state=ENDED、reason=DIAL_TIMEOUT、digits=10、owners 为空、1001 进入 waiting、仅有一张 0 ms 话单。若实现错误地在每位数字后重置 5000 ms 计时，呼叫会继续活动，测试直接失败。",
                ),
                labelled(
                    "自拟测试二：中继竞争与复用",
                    "三通出局同时拨号，C1、C2 应答后检查 C3=NO_TRUNK、两通旧呼叫仍 CONNECTED、T1/T2 归属正确。释放 C1 后断言 T1 与 C1 pairs 消失；C4 在 1300 ms 拨号，1700 ms 再次占用 T1，2100 ms 应答。该用例可发现覆盖旧归属、释放不全和复用失败。",
                ),
                labelled(
                    "测试文件",
                    "student_tests/test_my_case.py 包含两个 test_ 函数、17 个 assert，调用真实 Project、资源池和场景接口，不修改 grading，也不把预期结果写死到业务代码。",
                ),
            ]
        ],
    )


def fill_ai_clarification(filler):
    filler.replace_single_cell_table(
        13,
        [
            [
                labelled(
                    "使用工具",
                    "使用 Codex 进行文件夹阅读、接口分析、代码实现、测试定位、结果核对和报告排版；使用 Python、NumPy、Matplotlib 运行场景并生成资源图。未使用真实电话网或云端交换设备。",
                ),
                labelled(
                    "关键提示词",
                    "“请先阅读 README、PRD、评分测试和场景脚本，当前只实现一个模块；不得修改 grading、不得复制教师结果、不得写死 20 个场景；先说明输入输出、异常条件和验收命令，修改后运行相关测试并核对 calls、owners、pairs、PCM 和话单。”",
                ),
                labelled(
                    "需求澄清结果",
                    "确认最终任务不是只让页面显示 CONNECTED，而是四项证据一致：Call 状态正确；资源仍归属 call_id；双向 T/S 映射存在；PCM 输出符合手算。释放也必须同时清空这些结构，并生成唯一话单。",
                ),
            ]
        ],
    )


def fill_ai_decisions(filler):
    filler.replace_single_cell_table(
        14,
        [
            [
                labelled(
                    "采纳",
                    "采用配置驱动路由、完整本地优先和最长前缀；资源池全量检查后一次写入；本地被叫与中继在振铃阶段预留；超时使用 token、类型和状态三重过滤；finish 幂等清理；报告严格套用课程模板。",
                ),
            ],
            [
                labelled(
                    "修改",
                    "最初在本地被叫应答时误创建新呼叫，随后将 OFFHOOK 分支改为先识别 RINGING 被叫。最初把长内容自行重排成新报告结构，本次按老师要求改回模板原章节与原表格。",
                ),
            ],
            [
                labelled(
                    "拒绝",
                    "拒绝修改评分脚本、复制 teacher_results、把 passed 写死为 true、删除旧超时事件、只修改界面状态、为了复用而强行把 hooks 改为 0。这些做法无法在重新运行场景时保持资源、话路和话单一致。",
                ),
            ]
        ],
    )


def fill_failures(filler):
    filler.replace_single_cell_table(
        15,
        [
            [
                labelled(
                    "失败一：本地被叫应答",
                    "首次实现整机运行只有 10/20。日志中本地被叫 1002 的 OFFHOOK 创建了 C2，并立即以 USER_BUSY 结束，C1 保持 RINGING。定位到 OFFHOOK 分支顺序错误后，先查找该用户对应的本地 RINGING 呼叫并 answer；修复后运行 20/20。",
                ),
                labelled(
                    "失败二：测试环境依赖",
                    "当前机器缺少 pytest、pdf2image，在线安装被网络策略阻止。代码测试使用标准库兼容运行器执行评分测试函数，51 项结构与代码检查通过、0 项失败；标准评分环境仍保留 pytest 命令。Word 页面使用 XML 结构检查、浏览器渲染和 Windows PDF 栅格化复核。",
                ),
                command("python -m src.run_experiment"),
                command("python -m pytest grading student_tests -q"),
                labelled(
                    "核对结果",
                    "重新运行后 20/20，日志 150 行、话单 15 张；scenario_results、call_events 和 cdr 与磁盘 JSON 完全一致；释放后 owners、pairs 为空；模板源文件 SHA-256 保持 da6cce…afba。",
                ),
            ]
        ],
    )


def fill_acceptance_limits(filler):
    filler.replace_single_cell_table(
        16,
        [
            [
                labelled(
                    "验收结论",
                    "路由、资源、呼叫控制、话单和 20 个场景均已通过；五个结果文件存在并能由本人实现重新生成；两个自拟测试和五份过程文档完整；本报告已按课程模板填写。",
                ),
                labelled(
                    "未完成项",
                    "当前未执行远程 Push，PR 链接和 Actions 全班成绩表尚不可填写；本地提交编号为 0bf22fc。报告不把本地验收误报为远程评分。",
                ),
                labelled(
                    "模型假设",
                    "使用逻辑毫秒、串行事件队列和软件模拟外线，不覆盖线路抖动、信号重传、时钟同步、媒体编码、并发 CPU 调度或真实物理链路故障。T/S 网络固定为 2 条链路、32 时隙和单帧缓存。",
                ),
                labelled(
                    "扩展方向",
                    "期末可增加呼叫排队、会议、转移、前转、权限、号码变更、更多中继与多级交换；增加费率与账单周期；在操作台加入逐步回放、故障注入和一致性检查；继续保留原子资源、统一释放和真实 PCM 验证。",
                ),
            ]
        ],
    )


def fill_submission_check(document_root):
    for p in document_root.findall(".//" + q("w:p")):
        text = "".join(t.text or "" for t in p.iter(q("w:t")))
        if text.startswith("提交检查："):
            for child in list(p):
                if child.tag != q("w:pPr"):
                    p.remove(child)
            p.append(
                make_run(
                    "提交检查：☑本人姓名学号  ☑四份任务源码  ☑五份过程文档  ☑五个结果文件  "
                    "☑两个自拟测试  □PR机器人反馈  □Actions全班成绩表（待远程创建 PR）",
                    size=20,
                )
            )
            return
    raise RuntimeError("submission checklist paragraph not found")


def page_break_before_prompt(document_root, prefix):
    for p in document_root.findall(".//" + q("w:p")):
        text = "".join(t.text or "" for t in p.iter(q("w:t")))
        if text.startswith(prefix):
            ppr = p.find(q("w:pPr"))
            if ppr is None:
                ppr = node("w:pPr")
                p.insert(0, ppr)
            if ppr.find(q("w:pageBreakBefore")) is None:
                insert_at = 1 if ppr.find(q("w:pStyle")) is not None else 0
                ppr.insert(insert_at, node("w:pageBreakBefore"))
            return
    raise RuntimeError(f"prompt not found: {prefix}")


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
    if not any(
        item.get("Extension", "").lower() == "png"
        for item in root.findall(f"{{{CT_NS}}}Default")
    ):
        default = ET.Element(f"{{{CT_NS}}}Default")
        default.set("Extension", "png")
        default.set("ContentType", "image/png")
        root.insert(0, default)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def validate_output(media):
    with zipfile.ZipFile(OUTPUT) as z:
        if z.testzip():
            raise RuntimeError("corrupt output package")
        root = ET.fromstring(z.read("word/document.xml"))
        text = "".join(t.text or "" for t in root.iter(q("w:t")))
        if "【请填写】" in text or "【 】" in text:
            raise RuntimeError("template placeholders remain")
        for required in ["20/20", "NO_TRUNK", "0xD5", "TDD", "尚未创建 PR"]:
            if required not in text:
                raise RuntimeError(f"missing report evidence: {required}")
        if len(z.read("word/document.xml")) < 80000:
            raise RuntimeError("document content is unexpectedly short")
        print("paragraphs", len(root.findall(".//" + q("w:p"))))
        print("tables", len(root.findall(".//" + q("w:tbl"))))
        print("images", len(root.findall(".//" + q("w:drawing"))))
        print("document text characters", len(text))


def main():
    if hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() != EXPECTED_TEMPLATE_SHA256:
        raise RuntimeError("the retained template changed after distillation")
    with zipfile.ZipFile(TEMPLATE) as src:
        document_raw = src.read("word/document.xml")
        root = ET.fromstring(document_raw)
        filler = TemplateFiller(root)
        fill_metadata(filler)
        fill_user_plan(filler)
        fill_module_plan(filler)
        fill_acceptance_plan(filler)
        fill_architecture(filler)
        fill_principles(filler)
        fill_hand_calculation(filler)
        fill_resource_figure(filler)
        fill_actual_values(filler)
        fill_graph_analysis(filler)
        fill_tdd_one(filler)
        fill_tdd_two(filler)
        fill_self_tests(filler)
        fill_ai_clarification(filler)
        fill_ai_decisions(filler)
        fill_failures(filler)
        fill_acceptance_limits(filler)
        fill_submission_check(root)
        for prompt_prefix in ["解释原子资源申请"]:
            page_break_before_prompt(root, prompt_prefix)
        document_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)

        with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as dst:
            for item in src.infolist():
                raw = src.read(item.filename)
                if item.filename == "word/document.xml":
                    raw = document_xml
                elif item.filename == "word/_rels/document.xml.rels":
                    raw = patch_relationships(raw, filler.media)
                elif item.filename == "[Content_Types].xml":
                    raw = patch_content_types(raw)
                dst.writestr(item, raw)
            for target, path in filler.media.values():
                dst.writestr(target, path.read_bytes())
    print(OUTPUT)
    validate_output(filler.media)


if __name__ == "__main__":
    main()
