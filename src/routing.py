"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    if not digits:
        return {'kind': 'INCOMPLETE'}
        
    if not all('0' <= c <= '9' for c in digits):
        return {'kind': 'INVALID'}

    if digits == caller:
        return {'kind': 'SELF_CALL', 'target': digits}

    if digits in users:
        return {'kind': 'LOCAL', 'target': digits}

    matched_routes = []
    for r in routes:
        if digits.startswith(r['prefix']) and len(digits) == r['length']:
            matched_routes.append(r)
            
    if matched_routes:
        matched_routes.sort(key=lambda x: len(x['prefix']), reverse=True)
        best_route = matched_routes[0]
        # 区分 OUT 中继组和其他未知组
        if best_route['group'] == 'OUT':
            return {'kind': 'TRUNK', 'target': digits, 'group': best_route['group']}
        else:
            return {'kind': 'NO_ROUTE', 'target': digits, 'group': best_route['group']}

    for u in users:
        if u.startswith(digits):
            return {'kind': 'INCOMPLETE'}

    for r in routes:
        if r['prefix'].startswith(digits) or (digits.startswith(r['prefix']) and len(digits) < r['length']):
            return {'kind': 'INCOMPLETE'}

    return {'kind': 'INVALID'}