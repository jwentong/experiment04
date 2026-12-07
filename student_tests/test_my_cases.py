"""自拟测试：聚焦资源竞争与事件先后，验证释放彻底性和等待挂机语义。"""
from src.project import Project
from src.scenarios import dial


def test_no_trunk_leaves_no_residue():
    """中继全忙时第三通必须结束为 NO_TRUNK，且不残留主叫资源。

    要发现的错误：占中继失败后把主叫 user 资源留在 owners 里，
    或者失败清理时误删已接通呼叫的 T1/T2 占用。
    """
    s = Project()
    for user, number in [('1001', '9001'), ('1002', '9002'), ('1003', '9003')]:
        dial(s, user, number)
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(1000)
    assert s.calls['C3'].reason == 'NO_TRUNK'
    assert 'user:1003' not in s.pool.owners
    assert len(s.pool.owners) == 4
    assert s.calls['C1'].state == 'CONNECTED' and s.calls['C2'].state == 'CONNECTED'
    assert len(s.tables.pairs) == 2


def test_waiting_user_blocks_new_call():
    """主叫挂机后对端仍摘机，进入 waiting，既不能再拨号也不能被叫。

    要发现的错误：把对端 hooks 强制改成 0，导致对端可以立刻再发起呼叫；
    或在 waiting 状态下仍受理新呼叫，造成同一用户两通话路。
    """
    s = Project()
    dial(s, '1001', '1002')
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    s.enqueue(1200, 'ONHOOK', '1001')
    s.run(1200)
    assert s.waiting == {'1002'}

    s.enqueue(1300, 'OFFHOOK', '1002')
    s.run(1300)
    assert len(s.calls) == 1, '等待挂机的用户重复摘机不得新建呼叫'

    dial(s, '1003', '1002', 1400)
    s.run(2000)
    assert s.calls['C2'].reason == 'USER_BUSY'
    assert s.pool.owners == {}


def test_release_after_answer_clears_trunk():
    """出局呼叫应答后外线挂机，必须同时释放中继与主叫资源。

    要发现的错误：只释放 trunk 键而漏掉 user 键，或只断话路不清交换表。
    """
    s = Project()
    dial(s, '1001', '9001')
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED'
    assert set(s.pool.owners) == {'user:1001', 'trunk:T1'}

    s.enqueue(1500, 'HANGUP', call_id='C1')
    s.run(1500)
    assert s.calls['C1'].reason == 'NORMAL_CLEAR'
    assert s.pool.owners == {}
    assert s.tables.pairs == {}
    assert s.records[0]['duration_ms'] == 700
