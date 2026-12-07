"""自拟测试：针对资源竞争与事件先后两个反例做真实接口断言。

反例一（资源原子性）：某呼叫一次性申请多个资源时，只要其中一个已被他人占用，
整体必须失败且不得留下任何半占用。若实现先写后查，u1 会被误留成 A 的占用，
后续即使 A 失败也会让别人永远拿不到 u1。
反例二（中继耗尽不破坏已接通呼叫）：三条出局呼叫只有两条中继，第三条必须得到
NO_TRUNK，但前两条已接通呼叫的话路与资源必须原封不动，不能被失败分支清理掉。
"""
from src.resources import ResourcePool
from src.project import Project
from src.scenarios import dial


def test_partial_acquire_leaves_no_residue():
    pool = ResourcePool()
    assert pool.acquire('A', ['user:1001', 'trunk:T1'])
    # B 抢占 T1，A 改为同时申请一个空闲与一个被占资源，必须整体失败。
    assert not pool.acquire('B', ['user:1002', 'trunk:T1'])
    assert pool.owners == {'user:1001': 'A', 'trunk:T1': 'A'}
    assert pool.acquire('B', ['user:1002'])
    assert pool.release('A') == 2
    assert pool.owners == {'user:1002': 'B'}


def test_trunk_exhaustion_preserves_connected_calls():
    s = Project()
    for user, number in [('1001', '9001'), ('1002', '9002'), ('1003', '9003')]:
        dial(s, user, number)
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(800)
    assert s.calls['C3'].reason == 'NO_TRUNK'
    assert s.calls['C1'].state == 'CONNECTED' and s.calls['C2'].state == 'CONNECTED'
    assert len(s.tables.pairs) == 2
    assert s.pool.owners == {'user:1001': 'C1', 'user:1002': 'C2', 'trunk:T1': 'C1', 'trunk:T2': 'C2'}
    # 外线挂断一通后，中继应能被后续呼叫重新使用。
    s.enqueue(900, 'HANGUP', call_id='C1')
    s.run(900)
    dial(s, '1004', '9003', 1000)
    s.enqueue(1800, 'ANSWER', call_id='C4')
    s.run(1800)
    assert s.calls['C4'].trunk == 'T1' and s.calls['C4'].state == 'CONNECTED'
    assert s.calls['C2'].state == 'CONNECTED'


def test_stale_timer_does_not_drop_connected_call():
    s = Project()
    dial(s, '1001', '1002')
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    # 原始 DIAL 计时器在 5000ms 到期，但呼叫早已接通，旧 token 必须被忽略。
    s.run(10400)
    assert s.calls['C1'].state == 'CONNECTED'
    assert len(s.tables.pairs) == 1
    assert 'user:1001' in s.pool.owners and 'user:1002' in s.pool.owners
