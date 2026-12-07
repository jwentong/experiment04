"""自拟测试一：部分资源已被占用时，整笔申请必须失败且不得遗留任何占用。

设计动机：ResourcePool 若"边检查边写入"，在多键申请的中途失败时会把
已写入的键留在 owners 中，形成无法释放的僵尸资源。本项目要发现的具体错误是：
acquire('B', ['user:1002', 'user:1003']) 失败后 owners 里残留 'user:1003' -> 'B'。
"""
from src.project import Project
from src.resources import ResourcePool


def test_partial_acquire_leaves_nothing_behind():
    pool = ResourcePool()
    assert pool.acquire('A', ['user:1001', 'trunk:T1']) is True
    # 'user:1001' 属于 A，整笔申请必须失败
    assert pool.acquire('B', ['user:1002', 'user:1001', 'trunk:T2']) is False
    # 失败后键集合与申请前完全一致，不能残留 'user:1002' 或 'trunk:T2'
    assert pool.owners == {'user:1001': 'A', 'trunk:T1': 'A'}
    assert pool.release('A') == 2
    assert pool.owners == {}


def test_busy_call_does_not_damage_connected_call():
    """第二通打向已接通的分机时，只能得到 USER_BUSY，不得拆掉原有话路。"""
    s = Project()
    s.enqueue(0, 'OFFHOOK', '1001')
    for i, digit in enumerate('1002', 1):
        s.enqueue(i * 100, 'DIGIT', '1001', digit)
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED'
    owners_before = dict(s.pool.owners)

    s.enqueue(900, 'OFFHOOK', '1003')
    for i, digit in enumerate('1002', 1):
        s.enqueue(900 + i * 100, 'DIGIT', '1003', digit)
    s.run(1400)

    assert s.calls['C2'].reason == 'USER_BUSY'
    assert s.calls['C1'].state == 'CONNECTED'
    # C2 的失败不能改动 C1 的资源归属和 T/S 表
    assert s.pool.owners == owners_before
    assert len(s.tables.pairs) == 1
    assert s.records[0]['duration_ms'] == 0
    # C1 应仍能交换字节
    from src.switch_engine import exchange_frame, sample_frame
    f = sample_frame()
    o = exchange_frame(f, s.tables)
    assert int(o[0, 1]) == int(f[0, 2]) and int(o[0, 2]) == int(f[0, 1])
