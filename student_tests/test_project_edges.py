from src.project import Project
from src.resources import ResourcePool


def test_failed_multi_resource_acquire_is_atomic():
    pool = ResourcePool()
    assert pool.acquire("A", ["user:1001"])
    assert pool.acquire("B", ["trunk:T1"])

    assert not pool.acquire("C", ["user:1002", "trunk:T1"])
    assert pool.owners == {
        "user:1001": "A",
        "trunk:T1": "B",
    }


def test_exhausted_trunks_do_not_disturb_existing_calls():
    project = Project()
    for user, number in [
        ("1001", "9001"),
        ("1002", "9002"),
        ("1003", "9003"),
    ]:
        project.enqueue(0, "OFFHOOK", user)
        for index, digit in enumerate(number, 1):
            project.enqueue(index * 100, "DIGIT", user, digit)

    project.run(400)

    assert project.calls["C1"].state == "RINGING"
    assert project.calls["C2"].state == "RINGING"
    assert project.calls["C3"].state == "ENDED"
    assert project.calls["C3"].reason == "NO_TRUNK"
    assert project.pool.owners["trunk:T1"] == "C1"
    assert project.pool.owners["trunk:T2"] == "C2"
