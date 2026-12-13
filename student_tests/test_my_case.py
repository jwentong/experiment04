"""自拟测试：路由配置校验与外线事件边界。

这两项都对应 PRD 中写明、但容易漏掉的行为：
1) 路由表中“相同前缀 + 相同长度”不允许重复配置，否则最长前缀匹配会产生歧义；
2) ANSWER/HANGUP 只对外线呼叫生效，本地呼叫收到 HANGUP 必须原样忽略。
"""
import pytest

from src.project import Project
from src.resources import ResourcePool
from src.routing import resolve
from src.config import USERS


def test_duplicate_route_config_is_rejected():
    routes = [
        {'prefix': '9', 'length': 4, 'group': 'OUT'},
        {'prefix': '9', 'length': 4, 'group': 'OUT2'},
    ]
    with pytest.raises(ValueError):
        resolve('9001', '1001', USERS, routes)


def test_hangup_only_applies_to_trunk_calls():
    s = Project()
    s.enqueue(0, 'OFFHOOK', '1001')
    for i, digit in enumerate('1002', 1):
        s.enqueue(i * 100, 'DIGIT', '1001', digit)
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    call = s.calls['C1']
    assert call.state == 'CONNECTED'

    # 本地呼叫没有中继，外线 HANGUP 事件必须被忽略
    s.enqueue(900, 'HANGUP', call_id='C1')
    s.run(900)
    assert call.state == 'CONNECTED'
    assert len(s.tables.pairs) == 1
    assert s.records == []


def test_trunk_exhaustion_keeps_connected_calls():
    from src.scenarios import scenario

    s, ok = scenario('trunk_exhaustion')
    assert ok
    assert s.calls['C1'].state == 'CONNECTED' and s.calls['C2'].state == 'CONNECTED'
    assert s.calls['C3'].reason == 'NO_TRUNK'
    assert len(s.tables.pairs) == 2
    assert len(s.pool.owners) == 4


def test_release_only_removes_own_resources():
    pool = ResourcePool()
    pool.acquire('A', ['user:1001', 'trunk:T1'])
    pool.acquire('B', ['user:1002'])
    assert pool.release('A') == 2
    assert pool.owners == {'user:1002': 'B'}
    assert pool.release('A') == 0
