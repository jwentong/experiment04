from src.project import Project
from src.scenarios import dial
from src.switch_models import Endpoint


def test_busy_user_does_not_disconnect_existing_local_call():
    s = Project()
    dial(s, "1001", "1002")
    s.enqueue(800, "OFFHOOK", "1002")
    s.run(800)
    dial(s, "1003", "1002", 900)
    s.run(1400)

    assert s.calls["C2"].reason == "USER_BUSY"
    assert s.calls["C1"].state == "CONNECTED"
    assert s.calls["C1"].call_id in s.tables.pairs


def test_stale_dial_timeout_does_not_interrupt_ringing():
    s = Project()
    dial(s, "1001", "1002")
    s.enqueue(800, "OFFHOOK", "1002")
    s.run(800)
    old_token = s.calls["C1"].token - 1
    s.enqueue(5000, "TIMEOUT", call_id="C1", token=old_token, value="DIAL")
    s.run(5000)

    assert s.calls["C1"].state == "CONNECTED"
    assert s.calls["C1"].call_id in s.tables.pairs
