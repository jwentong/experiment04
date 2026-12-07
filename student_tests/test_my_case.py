"""自拟测试：中继耗尽不得破坏已接通呼叫；释放必须归还全部资源且只写一条话单。"""
from src.project import Project
from src.scenarios import dial
from src.switch_engine import sample_frame, exchange_frame


def test_no_trunk_keeps_connected_calls():
    s = Project()
    dial(s, '1001', '9001')
    dial(s, '1002', '9002')
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(800)
    before = dict(s.pool.owners)
    dial(s, '1003', '9003', start=900)
    s.run(1400)
    assert s.calls['C3'].reason == 'NO_TRUNK'
    assert s.calls['C1'].state == 'CONNECTED' and s.calls['C2'].state == 'CONNECTED'
    assert s.pool.owners == before


def test_release_returns_all_resources_and_one_record():
    s = Project()
    dial(s, '1001', '9001')
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.run(800)
    assert len(s.pool.owners) == 2
    s.enqueue(1200, 'HANGUP', call_id='C1')
    s.run(1200)
    assert s.pool.owners == {}
    assert len(s.records) == 1 and s.records[0]['duration_ms'] == 400
    s.finish(s.calls['C1'], 'NORMAL_CLEAR')
    assert len(s.records) == 1


def test_local_answer_swaps_pcm_bytes():
    s = Project()
    dial(s, '1001', '1002')
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    f = sample_frame(0)
    o = exchange_frame(f, s.tables)
    assert int(o[0, 1]) == int(f[0, 2]) and int(o[0, 2]) == int(f[0, 1])
