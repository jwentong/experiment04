"""按号码长度与最长前缀选择本地或出局路由。"""

DIGITS = set('0123456789')


def resolve(digits, caller, users, routes):
    """按README中的接口约定与验收场景实现。"""
    # 相同前缀与长度重复会让最长前缀匹配产生歧义，配置阶段直接拒绝
    seen = set()
    for route in routes:
        key = (route.get('prefix'), route.get('length'))
        if key in seen:
            raise ValueError('路由表中相同前缀与长度不能重复配置')
        seen.add(key)

    if not isinstance(digits, str) or any(ch not in DIGITS for ch in digits):
        return {'kind': 'INVALID'}

    if digits == '':
        return {'kind': 'INCOMPLETE'}

    # 完整本地号码优先：先判自己，再判本局其他用户
    if digits in users:
        if digits == caller:
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    # 仍可能是某个本地号码的前缀
    if any(user.startswith(digits) for user in users):
        return {'kind': 'INCOMPLETE'}

    # 长度正好等于路由长度且前缀匹配的，才是完整出局号码，取最长前缀
    matched = [
        route for route in routes
        if len(digits) == route.get('length') and digits.startswith(route.get('prefix', ''))
    ]
    if matched:
        best = max(matched, key=lambda route: len(route['prefix']))
        return {'kind': 'TRUNK', 'target': digits, 'group': best['group']}

    # 还没拨够长度、但继续按下去仍可能长成某条路由的号码
    for route in routes:
        prefix = route.get('prefix', '')
        if len(digits) < route.get('length', 0) and digits.startswith(prefix):
            return {'kind': 'INCOMPLETE'}

    return {'kind': 'INVALID'}
