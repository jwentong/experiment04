"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """完整本地号优先，其次匹配相同长度的最长路由前缀。"""
    seen = set()
    for route in routes:
        key = (route['prefix'], route['length'])
        if key in seen:
            raise ValueError('路由前缀和长度不得重复配置')
        seen.add(key)
    if not isinstance(digits, str) or any(ch not in '0123456789' for ch in digits):
        return {'kind': 'INVALID'}
    if not digits:
        return {'kind': 'INCOMPLETE'}
    if digits in users:
        return {'kind': 'SELF_CALL' if digits == caller else 'LOCAL', 'target': digits}
    matches = [r for r in routes
               if len(digits) == r['length'] and digits.startswith(r['prefix'])]
    if matches:
        route = max(matches, key=lambda r: len(r['prefix']))
        return {'kind': 'TRUNK', 'target': digits, 'group': route['group']}
    if any(user.startswith(digits) for user in users):
        return {'kind': 'INCOMPLETE'}
    if any(len(digits) < r['length'] and len(r['prefix']) <= r['length']
           and (r['prefix'].startswith(digits) or digits.startswith(r['prefix']))
           for r in routes):
        return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
