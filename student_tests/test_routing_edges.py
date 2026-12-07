"""配置交叉时仍须保持本地优先，并拒绝重复路由配置。"""
import pytest
from src.routing import resolve


def test_local_precedes_trunk_and_longer_route_stays_incomplete():
    routes = [{'prefix': '20', 'length': 4, 'group': 'OUT'},
              {'prefix': '204', 'length': 6, 'group': 'OUT'}]
    assert resolve('2002', '2001', ['2001', '2002'], routes) == {'kind': 'LOCAL', 'target': '2002'}
    assert resolve('20499', '2001', ['2001', '2002'], routes) == {'kind': 'INCOMPLETE'}
    assert resolve('204999', '2001', [], routes)['kind'] == 'TRUNK'
    assert resolve('٢٠٠٢', '2001', [], routes)['kind'] == 'INVALID'


def test_duplicate_prefix_and_length_is_configuration_error():
    routes = [{'prefix': '9', 'length': 4, 'group': group} for group in ['OUT', 'OTHER']]
    with pytest.raises(ValueError):
        resolve('9001', '1001', [], routes)
