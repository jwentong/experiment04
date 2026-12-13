"""学生自拟用例：资源原子性与中继耗尽不破坏已接通呼叫。

每个用例都先写清要发现的具体错误和手算预期，再写断言。
"""

from src.project import Project
from src.resources import ResourcePool
from src.scenarios import dial


def test_acquire_failure_leaves_no_partial_ownership():
    """反例1：一次申请多个资源时，任一键被占必须整体失败且不留下部分占用。

    手算：A 已占 u2；B 申请 [u1, u2] 应失败，且 u1 不得被写入（否则 B 只占了一半，
    后续释放与统计都会错乱）。owners 应保持 {'u2': 'A'} 不变。
    """
    pool = ResourcePool()
    assert pool.acquire('A', ['u2']) is True
    assert pool.acquire('B', ['u1', 'u2']) is False
    assert pool.owners == {'u2': 'A'}


def test_trunk_exhaustion_preserves_existing_calls():
    """反例2：中继耗尽时，第三通呼叫必须整通结束，且不破坏已接通的两通。

    手算：1001→9001 占 T1、1002→9002 占 T2，两通在外线应答后 CONNECTED；
    1003→9003 因无中继得到 NO_TRUNK。结束时：
      - C1、C2 仍 CONNECTED，话路 pairs 数量为 2；
      - 资源归属恰好 4 项（2 个主叫用户 + 2 条中继），C3 不得遗留任何 trunk 占用；
      - 话单恰好 1 条（C3，原因 NO_TRUNK）。
    若实现“先写一半再回滚”或误释放了 C1/C2 的中继，断言会立即失败。
    """
    s = Project()
    for user, number in [('1001', '9001'), ('1002', '9002'), ('1003', '9003')]:
        dial(s, user, number)
    s.enqueue(800, 'ANSWER', call_id='C1')
    s.enqueue(800, 'ANSWER', call_id='C2')
    s.run(800)

    c1, c2, c3 = s.calls['C1'], s.calls['C2'], s.calls['C3']
    assert c1.state == 'CONNECTED' and c1.trunk == 'T1'
    assert c2.state == 'CONNECTED' and c2.trunk == 'T2'
    assert c3.state == 'ENDED' and c3.reason == 'NO_TRUNK'
    assert len(s.tables.pairs) == 2
    assert s.pool.owners == {'user:1001': 'C1', 'user:1002': 'C2', 'trunk:T1': 'C1', 'trunk:T2': 'C2'}
    assert len(s.records) == 1 and s.records[0]['reason'] == 'NO_TRUNK'
