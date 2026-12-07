from src.resources import ResourcePool
from src.routing import resolve

def test_resource_atomicity():
    pool = ResourcePool()
    # 申请不存在的资源，应当成功
    assert pool.acquire("C1", ["user:1001", "user:1002"]) is True
    # 重复申请自己的资源，应当成功
    assert pool.acquire("C1", ["user:1001"]) is True
    # C2 抢已经被 C1 占用的资源，应当失败，且不能吞掉空闲资源
    assert pool.acquire("C2", ["user:1002", "user:1003"]) is False
    # 验证 C2 没有抢到 user:1003
    assert "user:1003" not in pool.owners

def test_routing_prefix():
    users = ["1001", "1002"]
    routes = [{"prefix": "9", "length": 4, "group": "OUT"}]
    # 拨了半个号
    assert resolve("100", "1001", users, routes)["kind"] == "INCOMPLETE"
    # 拨了本地号
    assert resolve("1002", "1001", users, routes)["kind"] == "LOCAL"
    # 拨了出局号
    assert resolve("9001", "1001", users, routes)["kind"] == "TRUNK"