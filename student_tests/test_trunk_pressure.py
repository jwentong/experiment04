"""自拟反例二：中继全忙时的第三通呼叫不得破坏已接通呼叫。

要发现的错误：选不到中继时没有把整通呼叫清理干净，或者错误地释放了别人的中继，
表现为第三通不是 NO_TRUNK，或前两通的 T/S 交换表/hooks 被改动。
"""
from src.project import Project
from src.scenarios import dial
from src.switch_engine import exchange_frame, sample_frame


def test_no_trunk_keeps_connected_calls():
    s = Project()
    dial(s, '1001', '9001')
    dial(s, '1002', '9002')
    dial(s, '1003', '9003')
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(800)

    assert s.calls['C3'].reason == 'NO_TRUNK'
    assert s.calls['C1'].state == 'CONNECTED'
    assert s.calls['C2'].state == 'CONNECTED'
    assert len(s.tables.pairs) == 2
    assert s.pool.owners['trunk:T1'] == 'C1'
    assert s.pool.owners['trunk:T2'] == 'C2'
    assert 'user:1003' not in s.pool.owners

    frame = sample_frame()
    out = exchange_frame(frame, s.tables)
    assert out[0, 1] == frame[1, 9]
    assert out[1, 9] == frame[0, 1]


def test_stale_dial_timeout_ignored():
    s = Project()
    dial(s, '1001', '1002')
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED'

    s.run(10400)  # 收号定时器与振铃定时器都已取消，不能把已接通呼叫拆掉
    assert s.calls['C1'].state == 'CONNECTED'
    assert len(s.tables.pairs) == 1
    assert s.calls['C1'].answer_ms == 800
