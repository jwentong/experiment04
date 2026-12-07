"""自拟反例一：资源申请必须是原子的，失败不得留下任何占用。

要发现的错误：acquire 逐个写入字典时，若中途发现某个键被占用，前面已经写入的键
会残留，导致后续呼叫再也拿不到这些资源。
"""
from src.resources import ResourcePool


def test_partial_acquire_leaves_no_residue():
    pool = ResourcePool()
    assert pool.acquire('C1', ['trunk:T1', 'user:1001'])
    assert not pool.acquire('C2', ['user:1002', 'trunk:T1'])
    assert pool.owners == {'trunk:T1': 'C1', 'user:1001': 'C1'}
    assert pool.release('C2') == 0
    assert pool.owners == {'trunk:T1': 'C1', 'user:1001': 'C1'}


def test_duplicate_keys_rejected_without_side_effect():
    pool = ResourcePool()
    try:
        pool.acquire('C1', ['user:1001', 'user:1001'])
    except ValueError:
        pass
    else:
        assert False, '同一个键重复出现必须抛 ValueError'
    assert pool.owners == {}
