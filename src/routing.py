"""按号码长度与最长前缀选择本地或出局路由。"""


def _ascii_digits(digits):
    return isinstance(digits, str) and all('0' <= ch <= '9' for ch in digits)


def resolve(digits, caller, users, routes):
    """返回 {kind} 或带 target/group 的字典；完整本地号优先，其次最长前缀路由。"""
    if not _ascii_digits(digits):
        return {'kind': 'INVALID'}
    local = [str(user) for user in users]
    plan = [(str(route['prefix']), int(route['length']), route.get('group')) for route in routes]
    seen = set()
    for prefix, length, _group in plan:
        if (prefix, length) in seen:
            raise ValueError('路由的前缀与长度不能重复')
        seen.add((prefix, length))
    if digits in local:
        return {'kind': 'SELF_CALL' if digits == caller else 'LOCAL', 'target': digits}
    matched = [(prefix, group) for prefix, length, group in plan
               if length == len(digits) and digits.startswith(prefix)]
    if matched:
        prefix, group = max(matched, key=lambda item: len(item[0]))
        return {'kind': 'TRUNK', 'target': digits, 'group': group}
    if any(user.startswith(digits) for user in local):
        return {'kind': 'INCOMPLETE'}
    for prefix, length, _group in plan:
        if prefix.startswith(digits) or (digits.startswith(prefix) and len(digits) < length):
            return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
