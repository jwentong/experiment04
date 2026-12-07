"""自拟反例：申请不能半成功，释放不能越过呼叫归属。"""
import pytest
from src.resources import ResourcePool


def test_conflict_preserves_earlier_owner_and_all_free_keys():
    pool = ResourcePool()
    assert pool.acquire('existing', ['trunk:T1'])
    before = dict(pool.owners)
    assert not pool.acquire('new', ['user:1003', 'trunk:T1', 'user:1004'])
    assert pool.owners == before
    assert pool.release('new') == 0
    assert pool.acquire('new', ['user:1003', 'trunk:T2'])
    assert pool.release('existing') == 1
    assert pool.owners == {'user:1003': 'new', 'trunk:T2': 'new'}


def test_duplicate_generator_keys_leave_existing_ownership_intact():
    pool = ResourcePool()
    assert pool.acquire('existing', ['user:1001'])
    with pytest.raises(ValueError):
        pool.acquire('new', iter(['trunk:T2', 'trunk:T2']))
    assert pool.owners == {'user:1001': 'existing'}
