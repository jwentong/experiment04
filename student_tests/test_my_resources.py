import pytest
from src.resources import ResourcePool

def test_atomic_acquire_failure():
    """测试资源申请的原子性：如果有任何一个资源被占用，则全部申请失败，不能发生部分占用。"""
    pool = ResourcePool()
    # 呼叫 C1 先占用 T1
    assert pool.acquire('C1', ['trunk:T1']) is True
    
    # 呼叫 C2 想同时占用 T1 和 T2，应该失败，因为 T1 已被占
    assert pool.acquire('C2', ['trunk:T1', 'trunk:T2']) is False
    
    # 核心验证：C2 不能因为申请失败而“偷偷”占用了 T2
    assert 'trunk:T2' not in pool.owners
    # 验证 C1 的占用不受影响
    assert pool.owners['trunk:T1'] == 'C1'

def test_duplicate_keys():
    """测试重复的键直接抛出 ValueError"""
    pool = ResourcePool()
    with pytest.raises(ValueError):
        pool.acquire('C1', ['user:1001', 'user:1001'])