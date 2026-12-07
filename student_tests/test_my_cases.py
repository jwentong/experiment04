from src.project import Project
from src.resources import ResourcePool


def test_resource_acquire_is_atomic_on_conflict():
    pool = ResourcePool()
    assert pool.acquire("C1", ["trunk:T1"])

    before = dict(pool.owners)
    assert not pool.acquire("C2", ["user:1001", "trunk:T1"])
    assert pool.owners == before


def test_unknown_route_group_finishes_without_leaking_resources():
    project = Project()
    project.routes = [{"prefix": "9", "length": 4, "group": "MISSING"}]
    project.enqueue(0, "OFFHOOK", "1001")
    for offset, digit in enumerate("9001", 1):
        project.enqueue(offset * 100, "DIGIT", "1001", digit)

    project.run(400)

    call = project.calls["C1"]
    assert call.state == "ENDED"
    assert call.reason == "NO_ROUTE"
    assert project.pool.owners == {}
    assert len(project.records) == 1
