"""号码分析：完整本地号优先，其次最长前缀路由，其余判断收号未完或非法。"""

def resolve(digits, caller, users, routes):
    """按 PRD 第 3 节返回 kind 字典。

    kind 取值：INCOMPLETE、INVALID、SELF_CALL、LOCAL、TRUNK。
    LOCAL/SELF_CALL 带 target；TRUNK 带 target 和 group。
    仅接受 ASCII 数字；空串或可能继续成号的串返回 INCOMPLETE。
    """
    # 空串仍是合法前缀，继续收号。
    if not digits:
        return {'kind': 'INCOMPLETE'}
    # 只接受 ASCII 数字，全角或其它字符直接非法。
    if any(ch not in '0123456789' for ch in digits):
        return {'kind': 'INVALID'}

    # 1) 完整本地号码优先匹配。
    if digits in users:
        if digits == caller:
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    # 2) 在“前缀匹配且长度等于 length”的路由中选最长前缀。
    best = None
    for route in routes:
        if digits.startswith(route['prefix']) and len(digits) == route['length']:
            if best is None or len(route['prefix']) > len(best['prefix']):
                best = route
    if best is not None:
        return {'kind': 'TRUNK', 'target': digits, 'group': best['group']}

    # 3) 无完整匹配，但还能继续构成合法号码则为 INCOMPLETE。
    for user in users:
        if user.startswith(digits):
            return {'kind': 'INCOMPLETE'}
    for route in routes:
        if route['prefix'].startswith(digits):
            return {'kind': 'INCOMPLETE'}
        if digits.startswith(route['prefix']) and len(digits) < route['length']:
            return {'kind': 'INCOMPLETE'}

    # 4) 否则非法。
    return {'kind': 'INVALID'}
