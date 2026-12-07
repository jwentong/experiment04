"""自拟测试二：振铃阶段取消外线呼叫后，中继必须立刻可被其他分机复用。

设计动机：若 finish 只在 CONNECTED 状态释放中继，振铃取消会留下
'trunk:T1' 归属，后续呼叫一直拿到 NO_TRUNK。这里还同时检查话单原因与资源键。
"""
from src.project import Project


def test_trunk_reusable_after_ringing_cancel():
    s = Project()
    s.enqueue(0, 'OFFHOOK', '1001')
    for i, digit in enumerate('9001', 1):
        s.enqueue(i * 100, 'DIGIT', '1001', digit)
    s.run(500)
    assert s.calls['C1'].state == 'RINGING'
    assert s.pool.owners == {'user:1001': 'C1', 'trunk:T1': 'C1'}

    s.enqueue(600, 'ONHOOK', '1001')
    s.run(600)
    assert s.calls['C1'].state == 'ENDED'
    assert s.calls['C1'].reason == 'CALLER_CANCEL'
    assert s.pool.owners == {} and s.tables.pairs == {}
    assert '1001' not in s.waiting          # 主叫真实挂机，不进入等待集合

    # 同一逻辑时间就该能用回 T1
    s.enqueue(600, 'OFFHOOK', '1002')
    for i, digit in enumerate('9002', 1):
        s.enqueue(600 + 0, 'DIGIT', '1002', digit)
    s.run(600)
    assert s.calls['C2'].state == 'RINGING' and s.calls['C2'].trunk == 'T1'
    s.enqueue(700, 'ANSWER', call_id='C2')
    s.run(700)
    assert s.calls['C2'].state == 'CONNECTED' and s.calls['C2'].answer_ms == 700
    assert s.records[0]['duration_ms'] == 0    # 振铃取消的通话未应答，计 0
