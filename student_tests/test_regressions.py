from src.project import Project
from src.resources import ResourcePool


def test_conflict_rolls_back_request_with_existing_ownership():
    pool = ResourcePool()
    assert pool.acquire("C1", ["user:1001"])
    assert pool.acquire("C2", ["trunk:T1"])

    request = iter(["user:1001", "trunk:T2", "trunk:T1"])
    assert not pool.acquire("C1", request)
    assert pool.owners == {"user:1001": "C1", "trunk:T1": "C2"}

    assert pool.release("C2") == 1
    assert pool.acquire("C1", iter(["user:1001", "trunk:T2", "trunk:T1"]))
    assert pool.release("C1") == 3
    assert pool.owners == {}


def test_ring_deadline_respects_same_time_enqueue_order():
    for answer_first in (True, False):
        exchange = Project()
        exchange.enqueue(0, "OFFHOOK", user="1001")
        for time_ms, digit in enumerate("1002", start=1):
            exchange.enqueue(time_ms, "DIGIT", user="1001", value=digit)
        deadline = 10_004
        if answer_first:
            exchange.enqueue(deadline, "OFFHOOK", user="1002")

        exchange.run(4)
        if not answer_first:
            exchange.enqueue(deadline, "OFFHOOK", user="1002")
        exchange.run(deadline)

        first_call = exchange.calls["C1"]
        if answer_first:
            assert first_call.state == "CONNECTED"
            assert first_call.answer_ms == deadline
            assert exchange.records == []
            assert "C1" in exchange.tables.pairs
        else:
            assert first_call.reason == "NO_ANSWER"
            assert len(exchange.records) == 1
            assert "C1" not in exchange.tables.pairs
            assert exchange.calls["C2"].caller == "1002"
            assert exchange.pool.owners == {"user:1002": "C2"}
