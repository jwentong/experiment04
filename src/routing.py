"""按号码长度与最长前缀选择本地或出局路由。"""


def resolve(digits, caller, users, routes):
    """返回 {'kind': ...}；本地号带 target，出局号带 target 与 group。"""
    if not isinstance(digits, str):
        return {'kind': 'INVALID'}
    if digits == '':
        return {'kind': 'INCOMPLETE'}
    # 只接受 ASCII 数字，全角数字与字母一律非法
    if not (digits.isascii() and digits.isdigit()):
        return {'kind': 'INVALID'}

    # 1) 完整本地号码优先
    if digits in users:
        kind = 'SELF_CALL' if digits == caller else 'LOCAL'
        return {'kind': kind, 'target': digits}

    # 2) 完整出局号码：前缀匹配且长度等于 length，取最长前缀
    matched = [r for r in routes
               if digits.startswith(r['prefix']) and len(digits) == r['length']]
    if matched:
        best = max(matched, key=lambda r: len(r['prefix']))
        return {'kind': 'TRUNK', 'target': digits, 'group': best['group']}

    # 3) 仍然可能组成合法号码：本地号码前缀，或路由可继续补足
    if any(str(u).startswith(digits) for u in users):
        return {'kind': 'INCOMPLETE'}
    for r in routes:
        if len(digits) <= r['length'] and (
                digits.startswith(r['prefix']) or r['prefix'].startswith(digits)):
            return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
