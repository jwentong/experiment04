"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """按README中的接口约定与验收场景实现。"""
    if not isinstance(digits, str) or any(ch < '0' or ch > '9' for ch in digits):
        return {'kind': 'INVALID'}

    # 同前缀、同长度的路由会形成歧义，提前拒绝错误配置。
    configured = []
    seen = set()
    for route in routes:
        prefix = route.get('prefix', '')
        length = route.get('length')
        key = (prefix, length)
        if key in seen:
            raise ValueError('路由前缀与长度不得重复')
        seen.add(key)
        configured.append(route)

    if digits in users:
        if digits == caller:
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    matches = [
        route for route in configured
        if len(digits) == route.get('length')
        and digits.startswith(str(route.get('prefix', '')))
    ]
    if matches:
        route = max(matches, key=lambda item: len(str(item.get('prefix', ''))))
        return {
            'kind': 'TRUNK',
            'target': digits,
            'group': route.get('group'),
        }

    if any(str(user).startswith(digits) for user in users):
        return {'kind': 'INCOMPLETE'}

    for route in configured:
        prefix = str(route.get('prefix', ''))
        length = route.get('length')
        if not isinstance(length, int) or length < len(prefix):
            continue
        if prefix.startswith(digits) or (
            digits.startswith(prefix) and len(digits) <= length
        ):
            return {'kind': 'INCOMPLETE'}

    return {'kind': 'INVALID'}
