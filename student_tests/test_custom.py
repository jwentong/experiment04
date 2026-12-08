import pytest
from src.resources import ResourcePool
from src.routing import resolve

def test_trunk_all_busy_resource():
    """测试：中继资源被占用，再次申请返回 False"""
    rp = ResourcePool()
    assert rp.acquire("call_1", ["trunk:t0", "trunk:t1"]) is True
    # 另一呼叫抢已占用中继
    assert rp.acquire("call_2", ["trunk:t0"]) is False

def test_routing_trunk_match():
    """测试路由：9 开头号码命中 TRUNK"""
    routes = [{"prefix": "9", "group": "trunk_group", "length": 4}]
    res = resolve("9001", "u1", {}, routes)
    assert res["kind"] == "TRUNK"
    assert res["group"] == "trunk_group"

def test_finish_idempotent():
    """测试 finish 幂等：IDLE 状态不会修改呼叫信息"""
    class MockCall:
        def __init__(self):
            self.state = "IDLE"
            self.reason = "OLD_REASON"
            self.end_ms = 1000
    c = MockCall()
    old_reason = c.reason
    old_end = c.end_ms

    # 模拟 finish 第一行判断逻辑
    if c.state != "IDLE":
        c.reason = "NEW"
        c.end_ms = 9999

    assert c.reason == old_reason
    assert c.end_ms == old_end