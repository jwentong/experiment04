"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """按README中的接口约定与验收场景实现。"""
    if not isinstance(digits, str) or any(ch not in '0123456789' for ch in digits):
        return {'kind': 'INVALID'}
    if not digits:
        return {'kind': 'INCOMPLETE'}
    if digits in users:
        return {'kind': 'SELF_CALL' if digits == caller else 'LOCAL', 'target': digits}
    matches = [r for r in routes if digits.startswith(r['prefix']) and len(digits) == r['length']]
    if matches:
        route = max(matches, key=lambda r: len(r['prefix']))
        return {'kind': 'TRUNK', 'target': digits, 'group': route['group']}
    possible = any(u.startswith(digits) for u in users)
    possible = possible or any(len(digits) < r['length'] and
                               (r['prefix'].startswith(digits) or digits.startswith(r['prefix']))
                               for r in routes)
    return {'kind': 'INCOMPLETE' if possible else 'INVALID'}
