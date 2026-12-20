"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """按本地号码表和最长前缀路由表分析号码。"""
    if not isinstance(digits, str):
        return {'kind': 'INVALID'}
    if digits == '':
        return {'kind': 'INCOMPLETE'}
    if not digits.isascii() or not all('0' <= char <= '9' for char in digits):
        return {'kind': 'INVALID'}

    if digits in users:
        if digits == caller:
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    exact = [route for route in routes
             if len(digits) == route.get('length')
             and digits.startswith(route.get('prefix', ''))]
    if exact:
        route = max(exact, key=lambda item: len(item['prefix']))
        if route.get('group') == 'OUT':
            return {'kind': 'TRUNK', 'target': digits, 'group': 'OUT'}
        return {'kind': 'TRUNK', 'target': digits, 'group': route.get('group')}

    could_be_local = any(number.startswith(digits) for number in users)
    could_be_route = any(len(digits) < route.get('length', 0)
                         and (digits.startswith(route.get('prefix', ''))
                              or route.get('prefix', '').startswith(digits))
                         for route in routes)
    if could_be_local or could_be_route:
        return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
