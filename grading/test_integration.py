import json,struct
from pathlib import Path
from src.scenarios import run_all,scenario

def test_all_scenarios():
    r,_,_=run_all();assert r['passed']==r['total']==20
def test_saved_results():
    r,logs,cdr=run_all()
    assert json.loads(Path('results/scenario_results.json').read_text(encoding='utf-8'))==r
    assert [json.loads(x) for x in Path('results/call_events.jsonl').read_text(encoding='utf-8').splitlines()]==logs
    assert json.loads(Path('results/cdr.json').read_text(encoding='utf-8'))==cdr
def test_metrics():
    assert json.loads(Path('results/metrics.json').read_text(encoding='utf-8'))==scenario('trunk_exhaustion')[0].snapshot()['stats']
def test_plot():
    b=Path('results/resource_timeline.png').read_bytes();assert b[:8]==b'\x89PNG\r\n\x1a\n';w,h=struct.unpack('>II',b[16:24]);assert w>=800 and h>=400
def test_operation_sequence():
    from src.project import Project
    s=Project();s.enqueue(0,'OFFHOOK','1001');s.run(0)
    for digit in '9001':s.enqueue(s.now,'DIGIT','1001',digit);s.run(s.now)
    s.enqueue(800,'ANSWER',call_id='C1');s.run(800);assert s.snapshot()['stats']['answered']==1
    s.enqueue(1200,'HANGUP',call_id='C1');s.run(1200);assert s.snapshot()['records'][0]['duration_ms']==400
