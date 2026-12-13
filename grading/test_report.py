"""每项5分。仅验证文档结构、内容长度和证据字段，不自动判断论述质量或开发先后真实性。"""
import re
from pathlib import Path
def sections(file,titles,minimum):
    text=Path(file).read_text(encoding='utf-8')
    assert not any(x in text for x in ['TODO','待填写','请填写'])
    for title in titles:
        m=re.search(r'^## '+re.escape(title)+r'\s*\n(.*?)(?=^## |\Z)',text,re.M|re.S)
        assert m and len(re.sub(r'\s','',m.group(1)))>=minimum
    return text
def test_spec():
    sections('SPEC.md',['用户与场景','范围与约束','关键决策','验收标准'],40)
def test_plan():
    sections('PLAN.md',['任务分解','先后依赖','阶段验收'],40)
def test_principles():
    sections('REPORT.md',['原理与手算'],100)
def test_analysis():
    sections('REPORT.md',['结果分析','反例与局限'],80)
def test_ai_process():
    text=sections('AI_LOG.md',['需求澄清','建议与决策','失败与修复','验证证据'],40)
    assert 'pytest' in text
def test_acceptance():
    text=sections('ACCEPTANCE.md',['验收对照','TDD记录一','TDD记录二'],60)
    assert all(w in text for w in ['预期','实际','失败','通过','命令','提交'])
