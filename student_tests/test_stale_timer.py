"""旧定时器事件不得破坏当前呼叫状态。"""

from src.project import Project


def test_stale_dial_timeout_keeps_ringing_call_and_resources():
    """旧DIAL超时到达时，已经振铃的呼叫必须保持不变。"""
    project = Project()

    project.enqueue(
        0,
        "OFFHOOK",
        user="1001",
    )

    for index, digit in enumerate("1002", start=1):
        project.enqueue(
            index * 100,
            "DIGIT",
            user="1001",
            value=digit,
        )

    # 400 ms时号码已经收全，呼叫应当进入振铃状态。
    project.run(until=400)

    call = project.calls["C1"]
    assert call.state == "RINGING"

    owners_before = dict(project.pool.owners)
    assert owners_before == {
        "user:1001": "C1",
        "user:1002": "C1",
    }

    # 摘机时建立的旧DIAL定时器会在5000 ms到达。
    # 此时呼叫已经处于RINGING，旧事件必须被忽略。
    project.run(until=5000)

    assert call.state == "RINGING"
    assert project.pool.owners == owners_before
    assert project.records == []
    