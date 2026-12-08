"""号码分析：完整本地号优先，其次按“前缀匹配且长度相等”的路由做最长前缀选择。"""


def resolve(digits, caller, users, routes):
    # 只接受 ASCII 数字；空串交给后续前缀判断（INCOMPLETE）。
    if any(ch not in '0123456789' for ch in digits):
        return {'kind': 'INVALID'}

    # 1. 完整本地号码优先
    if digits in users:
        return {'kind': 'SELF_CALL' if digits == caller else 'LOCAL', 'target': digits}

    # 2. 长度相等且前缀匹配的路由，取最长前缀
    matched = [r for r in routes if len(digits) == r['length'] and digits.startswith(r['prefix'])]
    if matched:
        best = max(matched, key=lambda r: len(r['prefix']))
        return {'kind': 'TRUNK', 'target': digits, 'group': best['group']}

    # 3. 仍可能形成合法号码则继续收号
    if any(u.startswith(digits) and len(digits) < len(u) for u in users):
        return {'kind': 'INCOMPLETE'}
    for r in routes:
        if len(digits) < r['length'] and (r['prefix'].startswith(digits) or digits.startswith(r['prefix'])):
            return {'kind': 'INCOMPLETE'}

    return {'kind': 'INVALID'}
