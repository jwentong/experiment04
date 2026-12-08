"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """号码分析：完整本地号码优先，其次按长度命中路由并取最长前缀。"""
    if not isinstance(digits, str) or any(ch not in '0123456789' for ch in digits):
        return {'kind': 'INVALID'}
    if digits in users:
        if digits == caller:
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}
    hit = [r for r in routes if digits.startswith(r['prefix']) and len(digits) == r['length']]
    if hit:
        best = max(hit, key=lambda r: len(r['prefix']))
        return {'kind': 'TRUNK', 'target': digits, 'group': best['group']}
    # 未收完：仍可能长成本地号码，或已进入某条路由但长度还不足。
    if any(u.startswith(digits) for u in users):
        return {'kind': 'INCOMPLETE'}
    if any(r['prefix'].startswith(digits) or (digits.startswith(r['prefix']) and len(digits) < r['length'])
           for r in routes):
        return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
