from src.resources import ResourcePool
from src.project import Project
from src.records import make_record


def test_resource_atomic_failure_no_leak():
    """验证资源申请原子性：部分失败时不残留任何占用"""
    pool = ResourcePool()
    # 预先占用其中一个资源
    pool.acquire("owner_a", ["res_1"])

    # 尝试申请包含已占用资源的组合
    ok = pool.acquire("owner_b", ["res_1", "res_2"])

    # 1. 整体申请失败
    assert ok is False
    # 2. 无泄漏：未被占用的 res_2 没有被残留占用
    assert "res_2" not in pool.owners
    # 3. 原有占用不受影响
    assert pool.owners["res_1"] == "owner_a"


def test_unanswered_call_record_rule():
    """验证振铃阶段无人应答的结束原因与话单规则"""
    s = Project()
    # 主叫摘机并拨完完整号码，进入振铃状态
    s.enqueue(0, 'OFFHOOK', '1001')
    number = '1002'
    for i, digit in enumerate(number, 1):
        s.enqueue(i * 100, 'DIGIT', '1001', digit)

    # 运行至振铃超时后
    s.run(10400)
    c = s.calls['C1']

    # 验证结束原因为无人应答
    assert c.reason == 'NO_ANSWER'
    assert c.state == 'ENDED'
    # 验证话单正常生成，未应答通话时长为0
    assert len(s.records) == 1
    assert s.records[0]['duration_ms'] == 0
    assert s.records[0]['callee'] == '1002'
