"""自拟测试：资源申请原子性和中继耗尽时的原呼叫保护。"""
from src.resources import ResourcePool
from src.scenarios import scenario


def test_resource_acquire_is_atomic_and_idempotent():
    pool = ResourcePool()
    assert pool.acquire('A', ['user:1001', 'trunk:T1']) is True

    before = dict(pool.owners)
    assert pool.acquire('B', ['user:1002', 'trunk:T1']) is False
    assert pool.owners == before

    assert pool.acquire('A', ['user:1001', 'trunk:T1']) is True
    assert pool.owners == before


def test_trunk_exhaustion_keeps_existing_calls():
    exchange, ok = scenario('trunk_exhaustion')
    assert ok is True
    assert exchange.calls['C1'].state == 'CONNECTED'
    assert exchange.calls['C2'].state == 'CONNECTED'
    assert exchange.calls['C3'].reason == 'NO_TRUNK'
    assert exchange.pool.owners['trunk:T1'] == 'C1'
    assert exchange.pool.owners['trunk:T2'] == 'C2'
    stats = exchange.snapshot()['stats']
    assert stats['attempts'] == 3
    assert stats['answered'] == 2
    assert stats['active'] == 2
    assert stats['trunks_used'] == 2
    assert stats['reasons'] == {'NO_TRUNK': 1}
