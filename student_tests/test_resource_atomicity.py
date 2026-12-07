"""资源池原子申请的学生自拟测试。"""

from src.resources import ResourcePool


def test_atomic_acquire_conflict_keeps_original_owners():
    """后续资源发生冲突时，不得遗留前面资源的部分占用。"""
    pool = ResourcePool()

    # 呼叫A先占用一个用户和一条中继。
    assert pool.acquire(
        "CALL-A",
        ["user:1001", "trunk:T1"],
    )

    owners_before = dict(pool.owners)

    # 呼叫B申请的user:1002原本空闲，但trunk:T1已被呼叫A占用。
    # 因为一次申请必须具有原子性，所以整个申请都应失败。
    assert not pool.acquire(
        "CALL-B",
        ["user:1002", "trunk:T1", "user:1003"],
    )

    # 失败后资源表必须与申请前完全一致。
    assert pool.owners == owners_before
    assert "user:1002" not in pool.owners
    assert "user:1003" not in pool.owners