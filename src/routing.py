"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """号码分析：返回 {'kind','target'|'group'} 字典。

    kind: INCOMPLETE / INVALID / SELF_CALL / LOCAL / TRUNK
    LOCAL 带 target；TRUNK 带 target 和 group；SELF_CALL 带 target。
    """
    if digits == caller:
        return {'kind': 'SELF_CALL', 'target': caller}
    if not digits:
        return {'kind': 'INCOMPLETE'}
    if not digits.isascii() or not digits.isdigit():
        return {'kind': 'INVALID'}
    if digits in users:
        return {'kind': 'LOCAL', 'target': digits}
    best = None
    for route in routes:
        prefix = route['prefix']
        if digits.startswith(prefix):
            if len(digits) == route['length']:
                if best is None or len(prefix) > len(best['prefix']):
                    best = route
            elif len(digits) < route['length']:
                return {'kind': 'INCOMPLETE'}
    if best:
        return {'kind': 'TRUNK', 'target': digits, 'group': best['group']}
    if any(u.startswith(digits) for u in users):
        return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
