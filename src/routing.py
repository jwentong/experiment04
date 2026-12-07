"""按号码长度与最长前缀选择本地或出局路由。"""


def _ascii_digits(value):
    return isinstance(value, str) and all('0' <= ch <= '9' for ch in value)


def resolve(digits, caller, users, routes):
    """按README中的接口约定与验收场景实现。"""
    if not _ascii_digits(digits):
        return {'kind': 'INVALID'}
    if digits == '':
        return {'kind': 'INCOMPLETE'}

    user_list = [str(user) for user in users]
    caller = str(caller)

    if digits in user_list:
        if digits == caller:
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    route_matches = []
    for route in routes:
        prefix = str(route.get('prefix', ''))
        length = route.get('length')
        if not _ascii_digits(prefix) or not isinstance(length, int):
            continue
        if len(digits) == length and digits.startswith(prefix):
            route_matches.append((len(prefix), route))

    if route_matches:
        _, best = max(route_matches, key=lambda item: item[0])
        return {'kind': 'TRUNK', 'target': digits, 'group': best.get('group')}

    # A shorter prefix of a local number can still become a complete number.
    if any(user.startswith(digits) and len(digits) < len(user) for user in user_list):
        return {'kind': 'INCOMPLETE'}

    # A route can also still become a complete number if the input is a
    # consistent prefix of the configured route prefix/length.
    for route in routes:
        prefix = str(route.get('prefix', ''))
        length = route.get('length')
        if not _ascii_digits(prefix) or not isinstance(length, int):
            continue
        if len(digits) < length and (prefix.startswith(digits) or digits.startswith(prefix)):
            return {'kind': 'INCOMPLETE'}

    return {'kind': 'INVALID'}
