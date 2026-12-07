import pytest

from src.project import Project
from src.resources import ResourcePool


def test_failed_batch_preserves_both_owners_and_leaves_trunk_available():
    pool = ResourcePool()
    assert pool.acquire("C1", ["user:1001"])
    assert pool.acquire("C2", ["user:1002"])

    # 批次同时包含己方资源、空闲中继和对方资源。
    before = pool.owners.copy()
    assert not pool.acquire("C1", ["user:1001", "trunk:T1", "user:1002"])
    assert pool.owners == before
    assert pool.acquire("C2", ["trunk:T1"])
    assert pool.release("C1") == 1
    assert pool.owners == {"user:1002": "C2", "trunk:T1": "C2"}


@pytest.mark.parametrize("answer_queued_first", [True, False])
def test_external_answer_and_ring_timeout_at_same_millisecond(answer_queued_first):
    exchange = Project()
    exchange.enqueue(0, "OFFHOOK", "1001")
    for time_ms, digit in enumerate("9001", start=1):
        exchange.enqueue(time_ms * 100, "DIGIT", "1001", digit)

    deadline = 10_400
    if answer_queued_first:
        exchange.enqueue(deadline, "ANSWER", call_id="C1")
    exchange.run(400)
    assert exchange.calls["C1"].state == "RINGING"
    assert exchange.pool.owners == {"user:1001": "C1", "trunk:T1": "C1"}
    if not answer_queued_first:
        exchange.enqueue(deadline, "ANSWER", call_id="C1")
    exchange.run(deadline)

    call = exchange.calls["C1"]
    if answer_queued_first:
        assert call.state == "CONNECTED"
        assert call.answer_ms == deadline
        assert "C1" in exchange.tables.pairs
        assert not exchange.records
    else:
        assert call.state == "ENDED"
        assert call.answer_ms is None
        assert not exchange.pool.owners
        assert not exchange.tables.pairs
        assert [(row["reason"], row["duration_ms"]) for row in exchange.records] == [
            ("NO_ANSWER", 0)
        ]
