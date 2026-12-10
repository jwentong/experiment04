"""自拟测试：资源竞争与事件先后两类错误。

- 资源原子性：一次申请含多个键时，任一键被占用就必须整体失败，不能留下部分占用。
- 中继耗尽：第三通出局呼叫被拒时，前两通已接通呼叫的话路和归属不得被破坏。
- 旧定时器：接通后到达的旧振铃超时不得把呼叫改回振铃或拆掉话路。
"""
from src.project import Project
from src.resources import ResourcePool
from src.scenarios import dial


def test_acquire_failure_leaves_no_partial_owner():
    pool = ResourcePool()
    assert pool.acquire('A', ['trunk:T1'])
    # B 同时申请 T2 与 T1，T1 已属于 A：整次申请失败，且 T2 不能被写入
    assert not pool.acquire('B', ['trunk:T2', 'trunk:T1'])
    assert pool.owners == {'trunk:T1': 'A'}
    assert pool.release('A') == 1 and pool.owners == {}


def test_no_trunk_keeps_connected_calls():
    s = Project()
    dial(s, '1001', '9001')
    dial(s, '1002', '9002')
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED' and s.calls['C2'].state == 'CONNECTED'

    # 第三通出局呼叫：T1、T2 都已占用，必须 NO_TRUNK 且不拆掉前两通
    dial(s, '1003', '9003', 900)
    s.run(1400)
    assert s.calls['C3'].reason == 'NO_TRUNK'
    assert len(s.tables.pairs) == 2
    assert sorted(k for k in s.pool.owners if k.startswith('trunk:')) == ['trunk:T1', 'trunk:T2']


def test_stale_ring_timeout_keeps_connected_call():
    s = Project()
    dial(s, '1001', '1002')
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED'
    # 振铃定时器在接通时已被取消，10400ms 的旧超时不得影响呼叫
    s.run(10400)
    assert s.calls['C1'].state == 'CONNECTED' and len(s.tables.pairs) == 1
