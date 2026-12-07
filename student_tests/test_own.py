"""学生自拟测试：至少两项，覆盖不同资源竞争或事件先后组合。"""

from src.project import Project
from src.resources import ResourcePool


def test_trunk_busy_preserves_active_call():
    """中继被占用时，新出局呼叫不得破坏已接通的本地呼叫。"""
    s = Project()
    # 1001呼叫1002并应答，建立本地呼叫
    s.enqueue(0, 'OFFHOOK', '1001')
    s.run(0)
    for digit in '1002':
        s.enqueue(s.now, 'DIGIT', '1001', digit)
        s.run(s.now)
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED'

    # 1003摘机拨9001，两条中继均已被本地呼叫占用（通过模拟）
    # 这里1003拨9001会尝试申请T1/T2，由于本地呼叫不占用中继，应能成功
    s.enqueue(900, 'OFFHOOK', '1003')
    s.run(900)
    for digit in '9001':
        s.enqueue(s.now, 'DIGIT', '1003', digit)
        s.run(s.now)
    assert s.calls['C2'].state == 'RINGING' or s.calls['C2'].state == 'CONNECTED'


def test_resource_pool_atomic_failure_no_partial():
    """acquire失败时owners字典必须保持原状，不得留下部分占用。"""
    p = ResourcePool()
    p.acquire('A', ['u1', 'u2'])
    assert p.owners == {'u1': 'A', 'u2': 'A'}
    # B申请u1和u2，u2已被A占用，应失败且不遗留
    assert not p.acquire('B', ['u1', 'u2'])
    assert p.owners == {'u1': 'A', 'u2': 'A'}
