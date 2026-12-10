from src.routing import resolve

def test_longest_prefix_routing():
    """测试最长前缀匹配原则"""
    users = ['1001', '1002']
    # 注意：这里两条路由的 group 都必须是 OUT，否则会因为题目规定“非 OUT 组返回 NO_ROUTE”而报错
    routes = [
        {'prefix': '9', 'length': 4, 'group': 'OUT'},
        {'prefix': '99', 'length': 5, 'group': 'OUT'}
    ]
    # 拨打 99123（长度5），应该优先匹配前缀 99 的路由
    res = resolve('99123', '1001', users, routes)
    assert res['kind'] == 'TRUNK'
    assert res['group'] == 'OUT'