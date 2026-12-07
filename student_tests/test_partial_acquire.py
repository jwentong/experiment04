from src.resources import ResourcePool


def test_partial_failure_leaves_no_partial_occupation():
    pool = ResourcePool()
    assert pool.acquire("C1", ["trunk:T1"]) is True
    before = dict(pool.owners)
    ok = pool.acquire("C2", ["user:1002", "trunk:T1"])
    assert ok is False
    assert pool.owners == before  # user:1002 不能被写入


def test_release_only_own_and_repeat_returns_zero():
    pool = ResourcePool()
    assert pool.acquire("C1", ["user:1001", "trunk:T1"]) is True
    assert pool.release("C1") == 2
    assert pool.release("C1") == 0