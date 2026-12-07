"""自拟测试：资源申请的原子性，以及中继耗尽不破坏已接通呼叫。"""
from src.resources import ResourcePool
from src.project import Project
from src.scenarios import dial


def test_partial_acquire_leaves_no_owner():
    """申请 [空闲 u1, 已占用 u2] 时应整体失败，不能只占用 u1。"""
    p = ResourcePool()
    assert p.acquire('A', ['u2'])            # u2 已被 A 占用
    assert not p.acquire('B', ['u1', 'u2'])  # u1 空闲、u2 被占 -> 整体失败
    assert p.owners == {'u2': 'A'}           # 不能留下 u1 的部分占用
    assert p.acquire('B', ['u1'])            # 单独申请 u1 应成功


def test_trunk_exhaustion_keeps_existing_calls():
    """第三通出局呼叫 NO_TRUNK 时，前两通已接通呼叫不受影响。"""
    s = Project()
    for u, n in [('1001', '9001'), ('1002', '9002'), ('1003', '9003')]:
        dial(s, u, n)
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(800)
    assert s.calls['C3'].reason == 'NO_TRUNK'
    assert s.calls['C1'].state == 'CONNECTED' and s.calls['C2'].state == 'CONNECTED'
    assert len(s.tables.pairs) == 2
    assert s.pool.owners.get('trunk:T1') == 'C1'
    assert s.pool.owners.get('trunk:T2') == 'C2'
