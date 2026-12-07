from src.project import Project
from src.resources import ResourcePool
from src.scenarios import dial


def test_partial_resource_request_keeps_existing_owner():
    pool = ResourcePool()
    assert pool.acquire("C1", ["user:1002"])

    assert not pool.acquire("C2", ["user:1001", "user:1002"])
    assert pool.owners == {"user:1002": "C1"}


def test_old_ring_timer_does_not_end_connected_call():
    switch = Project()
    dial(switch, "1001", "1002")
    switch.enqueue(800, "OFFHOOK", "1002")
    switch.run(10400)

    call = switch.calls["C1"]
    assert call.state == "CONNECTED"
    assert call.answer_ms == 800
    assert switch.pool.owners == {
        "user:1001": "C1",
        "user:1002": "C1",
    }
    assert len(switch.tables.pairs) == 1
