"""按号码长度与最长前缀选择本地或出局路由。"""

DIGITS = '0123456789'


def resolve(digits, caller, users, routes):
    """分析已收号码。

    kind 为 INCOMPLETE、INVALID、SELF_CALL、LOCAL 或 TRUNK。
    优先匹配完整本地号码，其次在「前缀匹配且长度等于 length」的路由中取最长前缀；
    仍可能形成合法号码时返回 INCOMPLETE，否则 INVALID。
    """
    if not isinstance(digits, str):
        digits = '' if digits is None else str(digits)
    if any(ch not in DIGITS for ch in digits):
        return {'kind': 'INVALID'}

    if digits and digits in users:
        if digits == caller:
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    matched = None
    for route in routes:
        prefix, length = route['prefix'], route['length']
        if len(digits) == length and digits.startswith(prefix):
            if matched is None or len(prefix) > len(matched['prefix']):
                matched = route
    if matched is not None:
        return {'kind': 'TRUNK', 'target': digits, 'group': matched['group']}

    if not digits:
        return {'kind': 'INCOMPLETE'}
    if any(user.startswith(digits) and len(user) > len(digits) for user in users):
        return {'kind': 'INCOMPLETE'}
    if any(len(digits) < route['length'] and digits.startswith(route['prefix']) for route in routes):
        return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
