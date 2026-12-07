"""自拟反例：中继耗尽后清理第三通不能破坏前两通及其PCM。"""
from src.project import Project
from src.scenarios import dial
from src.switch_engine import exchange_frame, sample_frame


def test_trunk_exhaustion_preserves_connected_calls_and_reuses_released_trunk():
    switch = Project()
    dial(switch, '1001', '9001')
    dial(switch, '1002', '9002')
    switch.enqueue(800, 'ANSWER', call_id='C1')
    switch.enqueue(800, 'ANSWER', call_id='C2')
    switch.run(800)
    owners = dict(switch.pool.owners)
    pairs = dict(switch.tables.pairs)
    dial(switch, '1003', '9003', 900)
    switch.run(1300)
    assert switch.calls['C3'].reason == 'NO_TRUNK'
    assert switch.pool.owners == owners
    assert switch.tables.pairs == pairs
    assert all(switch.calls[c].state == 'CONNECTED' for c in ['C1', 'C2'])
    frame = sample_frame()
    output = exchange_frame(frame, switch.tables)
    assert output[0, 1] == frame[1, 9] and output[1, 9] == frame[0, 1]
    assert output[0, 2] == frame[1, 10] and output[1, 10] == frame[0, 2]
    switch.enqueue(1400, 'HANGUP', call_id='C1')
    switch.enqueue(1400, 'ONHOOK', '1003')
    dial(switch, '1003', '9004', 1500)
    switch.enqueue(2000, 'ANSWER', call_id='C4')
    switch.run(2000)
    assert switch.calls['C4'].state == 'CONNECTED'
    assert switch.calls['C4'].trunk == 'T1'
    assert switch.calls['C2'].state == 'CONNECTED'
    assert switch.pool.owners['trunk:T2'] == 'C2'
    assert switch.pool.owners['trunk:T1'] == 'C4'
    assert '1001' in switch.waiting and switch.hooks['1001'] == 1
    assert len(switch.records) == 2
