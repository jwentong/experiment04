"""自拟测试：资源原子申请与中继耗尽不破坏已有呼叫。"""
from src.project import Project
from src.resources import ResourcePool
from src.scenarios import dial


def test_resource_acquire_atomic_no_partial_hold():
    """发现部分申请失败时遗留占用的错误。"""
    pool = ResourcePool()
    assert pool.acquire("C1", ["user:1001"]) is True
    # C2 申请两个键，其中一个已被 C1 占用，必须整体失败
    assert pool.acquire("C2", ["user:1002", "user:1001"]) is False
    assert "user:1002" not in pool.owners
    assert pool.owners == {"user:1001": "C1"}

    # 相同呼叫重复申请可成功
    assert pool.acquire("C1", ["user:1001"]) is True

    # 重复键抛 ValueError 且不修改 owners
    try:
        pool.acquire("C3", ["trunk:T1", "trunk:T1"])
        assert False, "duplicate keys must raise ValueError"
    except ValueError:
        pass
    assert pool.owners == {"user:1001": "C1"}

    # release 只删除本呼叫资源
    assert pool.acquire("C2", ["user:1002"]) is True
    assert pool.release("C1") == 1
    assert pool.owners == {"user:1002": "C2"}
    assert pool.release("C1") == 0


def test_trunk_exhaustion_preserves_existing_calls_and_reuses():
    """发现中继全忙时破坏已有呼叫或释放后无法复用的错误。"""
    s = Project()
    # 前三通外线呼叫在 0/100/200ms 发起，400ms 前占用 T1、T2
    for user, number in [("1001", "9001"), ("1002", "9002"), ("1003", "9003")]:
        dial(s, user, number)
    s.enqueue(800, "ANSWER", call_id="C1")
    s.enqueue(800, "ANSWER", call_id="C2")
    s.run(800)

    # 第三通应因中继全忙结束，且不影响前两通
    assert s.calls["C3"].reason == "NO_TRUNK"
    assert s.calls["C1"].state == "CONNECTED"
    assert s.calls["C2"].state == "CONNECTED"
    assert len(s.tables.pairs) == 2
    assert len(s.pool.owners) == 4

    # 释放 C1 后新呼叫应能复用 T1
    s.enqueue(1200, "HANGUP", call_id="C1")
    s.run(1200)
    dial(s, "1004", "9004", 1300)
    s.enqueue(1700, "ANSWER", call_id="C4")
    s.run(1700)
    assert s.calls["C4"].state == "CONNECTED"
    assert s.calls["C4"].trunk == "T1"