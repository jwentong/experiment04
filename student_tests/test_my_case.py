"""自拟测试：覆盖资源原子申请、中继耗尽保护、旧定时器忽略与真实PCM字节。

先于实现编写，用于 TDD：实现完成前应因 NotImplementedError 失败。
"""
from src.resources import ResourcePool
from src.project import Project
from src.scenarios import dial
from src.switch_engine import sample_frame, exchange_frame


def test_partial_acquire_atomic_and_release():
    """第二个资源被占用时，第一项资源不得留下部分占用；释放只清本呼叫资源。"""
    pool = ResourcePool()
    assert pool.acquire('C1', ['user:1001', 'trunk:T1']) is True
    assert pool.acquire('C2', ['user:1002', 'trunk:T1']) is False
    assert pool.owners == {'user:1001': 'C1', 'trunk:T1': 'C1'}
    assert pool.release('C2') == 0
    assert pool.release('C1') == 2
    assert pool.owners == {}


def test_trunk_exhaustion_preserves_connected_calls():
    """T1/T2 全忙时第三通出局必须 NO_TRUNK，且不得破坏两通已接通呼叫。"""
    s = Project()
    dial(s, '1001', '9001')
    dial(s, '1002', '9002')
    dial(s, '1003', '9003')
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED' and s.calls['C2'].state == 'CONNECTED'
    assert s.calls['C3'].state == 'ENDED' and s.calls['C3'].reason == 'NO_TRUNK'
    assert s.pool.owners['trunk:T1'] == 'C1' and s.pool.owners['trunk:T2'] == 'C2'
    assert len(s.tables.pairs) == 2


def test_stale_timers_ignored_after_answer():
    """接通后旧 DIAL/RING 超时必须按 token 忽略，不得结束呼叫或写话单。"""
    s = Project()
    s.enqueue(0, 'OFFHOOK', '1001')
    for i, digit in enumerate('1002', 1):
        s.enqueue(i * 100, 'DIGIT', '1001', digit)
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(10400)
    call = s.calls['C1']
    assert call.state == 'CONNECTED' and call.answer_ms == 800
    assert s.records == [] and len(s.tables.pairs) == 1


def test_local_pcm_bidirectional_bytes():
    """本地通话帧 0 的 TS1=3、TS2=6 必须交换为 TS1=6、TS2=3。"""
    s = Project()
    dial(s, '1001', '1002')
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    frame = sample_frame(0)
    out = exchange_frame(frame, s.tables)
    assert int(frame[0, 1]) == 3 and int(frame[0, 2]) == 6
    assert int(out[0, 1]) == 6 and int(out[0, 2]) == 3
