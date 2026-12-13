import pytest
from src.kernel import Call
from src.records import make_record,summarize

def test_answered_duration():
    c=Call('C1','1001',0,digits='1002',state='ENDED',answer_ms=800,end_ms=1200,reason='NORMAL_CLEAR')
    r=make_record(c);assert r['duration_ms']==400 and r['callee']=='1002' and r['start_ms']==0
def test_no_answer_zero():
    c=Call('C1','1001',0,state='ENDED',end_ms=10400,reason='NO_ANSWER')
    assert make_record(c)['duration_ms']==0
def test_answer_at_zero():
    c=Call('C1','1001',0,state='ENDED',answer_ms=0,end_ms=100)
    assert make_record(c)['duration_ms']==100
def test_active_rejected():
    with pytest.raises(ValueError):make_record(Call('C1','1001',0))
def test_zero_stats():
    assert summarize([],[],{})=={'attempts':0,'answered':0,'completed':0,'answer_rate':0.0,'active':0,'trunks_used':0,'duration_ms':0,'reasons':{}}
def test_stats_denominator():
    a=Call('C1','1001',0,state='ENDED',answer_ms=0,end_ms=100,reason='NORMAL_CLEAR');b=Call('C2','1003',0)
    s=summarize([a,b],[make_record(a)],{'user:1003':'C2','trunk:T1':'C2'})
    assert s['attempts']==2 and s['answered']==1 and s['answer_rate']==.5 and s['active']==1 and s['trunks_used']==1 and s['duration_ms']==100
