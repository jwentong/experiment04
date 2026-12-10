"""自拟反例：验证超时不重置、中继竞争和释放后复用。"""
from src.project import Project
from src.scenarios import dial


def test_partial_digits_do_not_extend_total_dial_timeout():
    exchange = Project()
    exchange.enqueue(0, "OFFHOOK", "1001")
    exchange.enqueue(1000, "DIGIT", "1001", "1")
    exchange.enqueue(2000, "DIGIT", "1001", "0")
    exchange.run(5000)

    call = exchange.calls["C1"]
    assert call.state == "ENDED"
    assert call.reason == "DIAL_TIMEOUT"
    assert call.digits == "10"
    assert not exchange.pool.owners
    assert "1001" in exchange.waiting
    assert len(exchange.records) == 1
    assert exchange.records[0]["duration_ms"] == 0


def test_third_trunk_call_does_not_disturb_active_calls_and_release_reuses_t1():
    exchange = Project()
    for user, number in [("1001", "9001"), ("1002", "9002"), ("1003", "9003")]:
        dial(exchange, user, number)
    exchange.enqueue(800, "ANSWER", call_id="C1")
    exchange.enqueue(800, "ANSWER", call_id="C2")
    exchange.run(800)

    assert exchange.calls["C1"].state == "CONNECTED"
    assert exchange.calls["C2"].state == "CONNECTED"
    assert exchange.calls["C3"].reason == "NO_TRUNK"
    assert exchange.pool.owners["trunk:T1"] == "C1"
    assert exchange.pool.owners["trunk:T2"] == "C2"
    assert len(exchange.tables.pairs) == 2

    exchange.enqueue(1200, "HANGUP", call_id="C1")
    exchange.run(1200)
    assert "trunk:T1" not in exchange.pool.owners
    assert "C1" not in exchange.tables.pairs

    dial(exchange, "1004", "9004", 1300)
    exchange.enqueue(2100, "ANSWER", call_id="C4")
    exchange.run(2100)
    assert exchange.calls["C4"].trunk == "T1"
    assert exchange.calls["C4"].state == "CONNECTED"
