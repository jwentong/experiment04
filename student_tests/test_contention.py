from src.resources import ResourcePool
from src.project import Project


def test_partial_retry_keeps_other_call_and_releases_only_own_keys():
    pool = ResourcePool()
    assert pool.acquire("C1", ["user:1001", "trunk:T1"])
    assert pool.acquire("C2", ["user:1002"])
    before = pool.owners.copy()
    assert not pool.acquire("C2", ["user:1002", "trunk:T2", "trunk:T1"])
    assert pool.owners == before
    assert pool.release("C1") == 2
    assert pool.acquire("C2", ["user:1002", "trunk:T1"])
    assert pool.release("C1") == 0
    assert pool.owners == {"user:1002": "C2", "trunk:T1": "C2"}


def test_answer_and_ring_timeout_in_both_orders_at_same_millisecond():
    for answer_first in (True, False):
        exchange = Project()
        exchange.enqueue(0, "OFFHOOK", "1001")
        for index, digit in enumerate("1002", start=1):
            exchange.enqueue(100 * index, "DIGIT", "1001", digit)
        if answer_first:
            exchange.enqueue(10400, "OFFHOOK", "1002")
        exchange.run(400)
        if not answer_first:
            exchange.enqueue(10400, "OFFHOOK", "1002")
        exchange.run(10400)
        call = exchange.calls["C1"]
        if answer_first:
            assert call.state == "CONNECTED" and call.answer_ms == 10400
            assert set(exchange.tables.pairs) == {"C1"} and not exchange.records
        else:
            assert call.state == "ENDED" and call.reason == "NO_ANSWER"
            assert exchange.calls["C2"].caller == "1002"
            assert exchange.pool.owners == {"user:1002": "C2"}
            assert exchange.waiting == {"1001"}
            assert not exchange.tables.pairs and len(exchange.records) == 1
