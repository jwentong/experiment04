"""按号码长度与最长前缀选择本地或出局路由。"""

DIGITS = '0123456789'


def resolve(digits, caller, users, routes):
    """返回 {'kind': ...}，LOCAL/SELF_CALL 带 target，TRUNK 带 target 与 group。

    判定顺序：完整本地号码 → 长度等于 length 且前缀匹配的路由（取最长前缀）
    → 还可能继续收成合法号码（INCOMPLETE）→ 否则 INVALID。
    """
    if not isinstance(digits, str):
        return {'kind': 'INVALID'}
    if any(ch not in DIGITS for ch in digits):
        return {'kind': 'INVALID'}

    users = [str(u) for u in users]

    # 1) 完整本地号码优先
    if digits in users:
        if digits == str(caller):
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    # 2) 出局路由：号码长度等于路由 length 且以 prefix 开头，取最长前缀
    matched = []
    for route in routes:
        prefix = str(route.get('prefix', ''))
        length = int(route.get('length', 0))
        if len(digits) == length and digits.startswith(prefix):
            matched.append((len(prefix), prefix, route))
    if matched:
        best = max(matched, key=lambda item: item[0])[2]
        return {'kind': 'TRUNK', 'target': digits, 'group': best.get('group')}

    # 3) 仍可能补成合法号码
    if any(user.startswith(digits) and len(user) > len(digits) for user in users):
        return {'kind': 'INCOMPLETE'}
    for route in routes:
        prefix = str(route.get('prefix', ''))
        length = int(route.get('length', 0))
        if len(digits) < length and digits.startswith(prefix):
            return {'kind': 'INCOMPLETE'}
        if prefix and prefix.startswith(digits):
            return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
