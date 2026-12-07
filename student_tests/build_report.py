"""依据教师Word模板及已验收的Markdown/运行证据生成本地报告包。"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from xml.etree import ElementTree

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = Path('E:/Prd/test4') / '新建文件夹'
DOCS = ['SPEC.md', 'PLAN.md', 'REPORT.md', 'AI_LOG.md', 'ACCEPTANCE.md']


def section(filename, title):
    text = (ROOT / filename).read_text(encoding='utf-8')
    match = re.search(r'^## ' + re.escape(title) + r'\s*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    if not match:
        raise ValueError(f'missing section {filename}: {title}')
    return match.group(1).strip()


def clean(text):
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
    return text.replace('`', '').strip()


def fill(cell, text):
    cell.text = ''
    for index, paragraph in enumerate(clean(text).split('\n\n')):
        p = cell.paragraphs[0] if index == 0 else cell.add_paragraph()
        p.text = paragraph


def flow_diagram(path):
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimSun']
    fig, ax = plt.subplots(figsize=(11, 4.3))
    ax.set(xlim=(0, 11), ylim=(0, 4.3))
    ax.axis('off')
    nodes = {
        'input': (0.3, 2.7, '用户事件\n浏览器 / 场景脚本'),
        'queue': (2.5, 2.7, 'Kernel\n时钟 / 事件队列'),
        'control': (4.7, 2.7, 'Project\n呼叫状态机'),
        'route': (7.0, 2.7, 'resolve\n号码分析'),
        'pool': (7.0, 1.0, 'ResourcePool\n资源归属 / 原子申请'),
        'switch': (4.7, 1.0, 'connect_pair\n双向 T/S 表 → PCM'),
        'record': (2.5, 1.0, 'finish / CDR\n挂机 / 超时清理'),
        'stats': (0.3, 1.0, 'summarize\n统计 / 操作台 / 文件'),
    }
    for x, y, label in nodes.values():
        ax.add_patch(FancyBboxPatch((x, y), 1.9, 0.9, boxstyle='round,pad=0.06',
                                   facecolor='#eef4fb', edgecolor='#35628d', linewidth=1.3))
        ax.text(x + .95, y + .45, label, ha='center', va='center', fontsize=10)
    for source, destination in [('input', 'queue'), ('queue', 'control'), ('control', 'route'),
                                ('route', 'pool'), ('pool', 'switch'), ('switch', 'record'), ('record', 'stats')]:
        x1, y1, _ = nodes[source]
        x2, y2, _ = nodes[destination]
        if y1 == y2:
            right = x2 > x1
            start, end = ((x1 + 1.95, y1 + .45), (x2 - .08, y2 + .45)) if right else ((x1 - .08, y1 + .45), (x2 + 1.95, y2 + .45))
        else:
            start, end = (x1 + .95, y1 - .08), (x2 + .95, y2 + .98)
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle='-|>', mutation_scale=13, color='#35628d'))
    ax.text(10.15, 2.15, '结束时：\n断开话路\n释放归属\n保留真实\n摘机状态', ha='center', va='center', fontsize=10, color='#38506a')
    fig.savefig(path, dpi=180, bbox_inches='tight', facecolor='white')
    plt.close(fig)


def all_paragraphs(document):
    yield from document.paragraphs
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from cell.paragraphs


def main():
    os.chdir(ROOT)
    DESTINATION.mkdir(parents=True, exist_ok=True)
    summary = json.loads(Path('results/scenario_results.json').read_text(encoding='utf-8'))
    grade = json.loads(Path('.grade/grade_report.json').read_text(encoding='utf-8'))
    cases = ElementTree.parse('evidence/final_pytest.xml').findall('.//testcase')
    assert len(cases) == 63 and all(not any(c.find(t) is not None for t in ('failure', 'error', 'skipped')) for c in cases)
    assert summary['passed'] == summary['total'] == 20
    diagram = Path('evidence/system_flow.png')
    flow_diagram(diagram)

    template = next(p for p in Path('materials').glob('*.docx') if 'PRD' not in p.name and not p.name.startswith('~$'))
    doc = Document(template)
    cover = {'姓名': '未提供', '完整学号': '未提供', '班级': '未提供',
             '实验日期': '2026年12月7日（本机UTC+08:00，以日志为准）', 'GitHub用户名': '未提供',
             'PR链接': '未创建，按用户要求由本人后续办理', '最终提交编号': '未提交，按用户要求由本人后续办理'}
    for row in doc.tables[0].rows[1:]:
        row.cells[1].text = cover[row.cells[0].text]

    content = {
        1: '\n\n'.join(section('SPEC.md', title) for title in ['用户与场景', '范围与约束']),
        2: '\n\n'.join(section('PLAN.md', title) for title in ['任务分解', '先后依赖']) + '\n\n' + section('SPEC.md', '关键决策'),
        3: section('SPEC.md', '验收标准') + '\n\n' + section('PLAN.md', '执行结果'),
        5: '\n\n'.join(p for p in section('REPORT.md', '原理与手算').split('\n\n') if p.startswith(('资源原子', 'DIAL计时'))),
        6: '\n\n'.join(p for p in section('REPORT.md', '原理与手算').split('\n\n') if p.startswith(('T交换', '1001与T1'))),
        9: section('REPORT.md', '结果分析'),
        10: section('ACCEPTANCE.md', 'TDD记录一'),
        11: section('ACCEPTANCE.md', 'TDD记录二'),
        12: section('ACCEPTANCE.md', '补充失败与修复'),
        13: section('AI_LOG.md', '需求澄清'),
        14: section('AI_LOG.md', '建议与决策'),
        15: section('AI_LOG.md', '失败与修复'),
        16: (f'公开与自拟测试实际{len(cases)}项全部通过，规定场景20/20；本地公开规则评分：实验{grade["experiment_score"]}/70、报告{grade["report_score"]}/30，总分{grade["score"]}/100。该结果不等于教师远端成绩。\n\n'
             + section('REPORT.md', '反例与局限') + '\n\n' + section('ACCEPTANCE.md', '最终复核')),
    }
    for index, text in content.items():
        fill(doc.tables[index].cell(0, 0), text)
    fill(doc.tables[4].cell(0, 0), '图1 用户事件、呼叫控制、资源、交换网络及话单统计的数据流。')
    doc.tables[4].cell(0, 0).add_paragraph().add_run().add_picture(str(diagram), width=Cm(15.4))
    doc.tables[4].cell(0, 0).add_paragraph('Kernel按时间与入队顺序驱动Project。业务资源和T/S表分别检查，结束后按归属释放；记录与统计回到操作台。')
    fill(doc.tables[7].cell(0, 0), '图2 本人实现运行生成的中继耗尽、释放复用资源阶梯图。')
    plot_paragraph = doc.tables[7].cell(0, 0).add_paragraph()
    plot_paragraph.alignment = 1
    plot_paragraph.add_run().add_picture('results/resource_timeline.png', width=Cm(12.5))
    actual = [
        '通过20/20；公开与自拟63/63。证据：scenario_results.json、final_pytest.log。',
        'attempts=3，answered=2，completed=1，active=2，trunks_used=2，answer_rate=2/3；原因仅NO_TRUNK。证据：metrics.json。',
        '场景首通answer_ms=800，end_ms=1200，duration_ms=400，NORMAL_CLEAR；浏览器本地话单1000ms。证据：cdr.json、console_verification.json。',
        '本地TS1接收6、TS2接收3；外线1001接收128、T1接收3；释放后0xD5=213；帧0结果在帧1可用。证据：test_project_edges.py。',
    ]
    for row, value in zip(doc.tables[8].rows[1:], actual):
        row.cells[1].text = value
    doc.tables[8].autofit = False
    for column, width in zip(doc.tables[8].columns, [Cm(3), Cm(13)]):
        column.width = width
    for row in doc.tables[8].rows:
        row.cells[0].width = Cm(3)
        row.cells[1].width = Cm(13)
    doc.paragraphs[3].text = '本报告依据教师模板填写，与五份Markdown文档及真实运行证据同步。原始失败日志保留；所有提交、push及PR由本人后续办理。'
    doc.paragraphs[-1].text = '交付核对：四份任务源码、五份过程文档、五个结果文件、13项自拟测试和真实TDD证据已备齐。姓名学号未提供；尚未提交、push、创建PR或查看教师Actions。'

    doc.add_page_break()
    doc.add_heading('附录一 真实Edge浏览器操作截图', level=1)
    images = [('console_local_connected.png', '图3 1001呼叫1002，真实页面显示CONNECTED。'),
              ('console_local_cdr.png', '图4 推进1秒后1001挂机，话单1000ms，1002仍等待真实挂机。'),
              ('console_trunk_exhaustion.png', '图5 前两通外线保持CONNECTED，第三通NO_TRUNK，中继占用2/2。'),
              ('console_trunk_reuse.png', '图6 C1释放后，C4复用T1，C2继续使用T2。')]
    for index, (name, caption) in enumerate(images):
        if index:
            doc.add_page_break()
        doc.add_paragraph(caption)
        doc.add_picture(str(Path('evidence') / name), width=Cm(16))
    doc.add_page_break()
    doc.add_heading('附录二 验证命令与交付位置', level=1)
    doc.add_paragraph(clean(section('REPORT.md', '复现命令')))
    doc.add_paragraph('自动化浏览器与报告构建是辅助工具，需在虚拟环境额外安装python-docx及playwright；四个业务模块及公开pytest只需仓库requirements.txt。Edge已在本机安装。')
    doc.add_paragraph('文件夹内REPORT.md为详细正文；SPEC、PLAN、AI_LOG、ACCEPTANCE为过程与逐项验收；results为五项真实产物；evidence为红绿日志、截图、浏览器状态及环境清单；local_grade为本地规则评分。提交状态：全部保留本地，尚未暂存、提交或推送。')

    for paragraph in all_paragraphs(doc):
        paragraph.paragraph_format.space_after = Pt(5)
        for run in paragraph.runs:
            run.font.name = '宋体'
            run.font.size = Pt(10.5)
            run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), '宋体')
    for index, p in enumerate([doc.paragraphs[0], doc.paragraphs[1]]):
        for run in p.runs:
            run.font.size = Pt(21 if index == 0 else 15)
            run.bold = True
    for index in [9, 10, 11, 12]:
        for p in doc.tables[index].cell(0, 0).paragraphs:
            p.paragraph_format.space_after = Pt(3)
    for table in doc.tables:
        for row in table.rows:
            height = row._tr.find(qn('w:trPr'))
            if height is not None:
                for node in list(height):
                    if node.tag == qn('w:trHeight'):
                        height.remove(node)
    footer = doc.sections[0].footer.paragraphs[0]
    footer.clear()
    footer.alignment = 1
    footer.add_run('实验四 · 本地验收报告 · 第 ')
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    footer._p.append(field)
    footer.add_run(' 页')
    path = DESTINATION / '实验四_小型数字程控交换机_实验报告.docx'
    doc.save(path)
    flattened = '\n'.join(p.text for p in all_paragraphs(Document(path)))
    assert not any(token in flattened for token in ['请填写', 'TODO', '通过【 】'])
    assert all(title in flattened for title in ['一 规格与开发计划', '二 原理与手算', '三 运行结果与分析', '四 TDD与反例验证', '五 AI协作与验收'])

    environment = {'captured_at': datetime.datetime.now().astimezone().isoformat(),
                   'python': sys.version, 'executable': sys.executable, 'platform': platform.platform(),
                   'base_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                   'packages': subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'], text=True).splitlines(),
                   'submission': '未暂存、未提交、未push、未创建PR'}
    Path('evidence/environment.json').write_text(json.dumps(environment, ensure_ascii=False, indent=2), encoding='utf-8')
    for name in DOCS:
        shutil.copy2(ROOT / name, DESTINATION / name)
    for folder, target in [('results', 'results'), ('evidence', 'evidence'), ('.grade', 'local_grade')]:
        shutil.copytree(ROOT / folder, DESTINATION / target, dirs_exist_ok=True)
    files = [ROOT / name for name in DOCS]
    files += [ROOT / 'src' / name for name in ['routing.py', 'resources.py', 'records.py', 'project.py']]
    files += list((ROOT / 'student_tests').glob('*.py'))
    files += [p for folder in ['results', 'evidence'] for p in (ROOT / folder).rglob('*') if p.is_file()]
    manifest = {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    manifest[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (DESTINATION / '交付文件_SHA256.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    (DESTINATION / '阅读说明.txt').write_text(
        '主报告：实验四_小型数字程控交换机_实验报告.docx\n'
        'Markdown正文与过程文档：REPORT、SPEC、PLAN、AI_LOG、ACCEPTANCE。\n'
        '规定场景20/20；公开与自拟测试63项通过；本地公开规则评分100/100，不代表教师云端成绩。\n'
        'results保存五项真实产物，evidence保存原始失败/通过日志、截图及状态，local_grade保存本地评分分项。\n'
        '姓名、学号、班级和GitHub用户名未提供，未虚构身份信息。\n'
        '仓库中的results被原有.gitignore忽略；本人后续提交时请按任务书处理这五项结果文件。\n'
        '全部提交操作按用户要求保留本人办理：未执行git add、commit、push、PR。\n', encoding='utf-8')
    print(f'Report generated from teacher template: {path}')
    print(f'Verified: {len(cases)} pytest cases; {summary["passed"]}/20 scenarios; local grade {grade["score"]}/100.')


if __name__ == '__main__':
    main()
