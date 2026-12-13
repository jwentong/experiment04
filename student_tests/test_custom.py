import pytest
from src.project import Project

def test_custom_trunk_exhaustion_and_release():
    """
    测试目的：发现“中继全部占用后，第三通呼叫被拒绝，且不会破坏已接通的两通呼叫；释放一通后，中继能被重新复用”的错误。
    """
    s = Project()
    # 三通呼叫同时发起
    for u, n in [('1001', '9001'), ('1002', '9002'), ('1003', '9003')]:
        s.enqueue(0, 'OFFHOOK', u)
        for i, d in enumerate(n, 1):
            s.enqueue(i * 10, 'DIGIT', u, d)
    
    # 推进到所有拨号完成
    s.run(100)
    
    # 前两通应答
    s.enqueue(200, 'ANSWER', call_id='C1')
    s.enqueue(200, 'ANSWER', call_id='C2')
    s.run(200)
    
    # 断言：C1 和 C2 接通，C3 因为中继耗尽被拒绝，且原因必须是 NO_TRUNK
    assert s.calls['C1'].state == 'CONNECTED'
    assert s.calls['C2'].state == 'CONNECTED'
    assert s.calls['C3'].state == 'ENDED'
    assert s.calls['C3'].reason == 'NO_TRUNK'
    
    # 释放 C1（外线挂机）
    s.enqueue(300, 'HANGUP', call_id='C1')
    s.run(300)
    
    # 第四通呼叫发起
    s.enqueue(400, 'OFFHOOK', '1004')
    for i, d in enumerate('9004', 1):
        s.enqueue(400 + i * 10, 'DIGIT', '1004', d)
    s.run(500)
    
    # 断言：C4 必须成功占用刚释放的 T1 中继进入 RINGING
    assert s.calls['C4'].state == 'RINGING'
    assert s.calls['C4'].trunk == 'T1'


def test_custom_duplicate_digit_and_timeout():
    """
    测试目的：发现“在收号阶段收到多余无效数字后，旧定时器如果超时，错误地影响新状态；或者收号超时未正确清理资源”的错误。
    """
    s = Project()
    # 1001 摘机
    s.enqueue(0, 'OFFHOOK', '1001')
    s.run(0)
    
    # 拨号 1002（在拨完最后一位时，状态应变为 RINGING）
    for i, d in enumerate('1002', 1):
        s.enqueue(i * 100, 'DIGIT', '1001', d)
    s.run(400)
    
    assert s.calls['C1'].state == 'RINGING'
    
    # 此时再发数字（属于无关用户或非 COLLECTING 状态），应该被忽略
    s.enqueue(500, 'DIGIT', '1001', '9')
    s.run(500)
    
    # 验证旧定时器：RING 计时器在 10400 超时，变为 NO_ANSWER
    # 之前 DIAL 阶段的 5000ms 定时器不能误触发
    s.run(10400)
    assert s.calls['C1'].state == 'ENDED'
    assert s.calls['C1'].reason == 'NO_ANSWER'
    assert len(s.pool.owners) == 0 # 资源必须全部释放