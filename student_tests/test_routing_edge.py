from src.routing import resolve

def test_prefix_but_not_full_length_is_incomplete():
    users = {"1001", "1002"}
    routes = [{"prefix": "9", "length": 4, "group": "OUT"}]
    result = resolve("90", "1001", users, routes)
    assert result["kind"] == "INCOMPLETE"