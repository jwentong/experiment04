"""自拟测试：资源原子申请与中继耗尽时的呼叫隔离。"""
from src.resources import ResourcePool
from src.project import Project
from src.scenarios import dial


def test_atomic_acquire_leaves_no_partial_owner():
    pool = ResourcePool()
    assert pool.acquire('A', ['user:1001'])
    assert pool.acquire('B', ['user:1002'])
    assert pool.acquire('C', ['user:1003', 'user:1001']) is False
    assert pool.owners == {'user:1001': 'A', 'user:1002': 'B'}
    assert pool.release('C') == 0


def test_trunk_exhaustion_keeps_existing_calls_intact():
    s = Project()
    dial(s, '1001', '9001')
    dial(s, '1002', '9002')
    dial(s, '1003', '9003')
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED' and s.calls['C1'].trunk == 'T1'
    assert s.calls['C2'].state == 'CONNECTED' and s.calls['C2'].trunk == 'T2'
    assert s.calls['C3'].reason == 'NO_TRUNK'
    assert len(s.tables.pairs) == 2
    assert s.pool.owners == {
        'user:1001': 'C1', 'trunk:T1': 'C1',
        'user:1002': 'C2', 'trunk:T2': 'C2',
    }
