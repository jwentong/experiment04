"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """返回号码分析结果：INCOMPLETE/INVALID/SELF_CALL/LOCAL/TRUNK。"""
    if not isinstance(digits, str):
        return {'kind': 'INVALID'}
    if not digits:
        return {'kind': 'INCOMPLETE'}
    if any(ch < '0' or ch > '9' for ch in digits):
        return {'kind': 'INVALID'}

    users = [str(u) for u in users]
    if digits in users:
        if digits == str(caller):
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    matches = []
    for route in routes:
        prefix = str(route['prefix'])
        length = int(route['length'])
        if digits.startswith(prefix) and len(digits) == length:
            matches.append((len(prefix), route))
    if matches:
        match = max(matches, key=lambda item: item[0])[1]
        return {'kind': 'TRUNK', 'target': digits, 'group': match['group']}

    can_complete = any(user.startswith(digits) for user in users)
    if not can_complete:
        for route in routes:
            prefix = str(route['prefix'])
            length = int(route['length'])
            if (prefix.startswith(digits) or digits.startswith(prefix)) and len(digits) < length:
                can_complete = True
                break
    return {'kind': 'INCOMPLETE' if can_complete else 'INVALID'}
