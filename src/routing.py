"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    # 1. 校验是否仅包含 ASCII 数字（允许空串）
    if digits:
        if not all('0' <= c <= '9' for c in digits):
            return {'kind': 'INVALID'}
    else:
        return {'kind': 'INCOMPLETE'}

    # 2. 优先匹配完整本地号码
    if digits in users:
        if digits == caller:
            return {'kind': 'SELF_CALL', 'target': digits}
        return {'kind': 'LOCAL', 'target': digits}

    # 3. 匹配路由（需要长度一致，并选最长前缀）
    matched_routes = [
        r for r in routes 
        if digits.startswith(r['prefix']) and len(digits) == r['length']
    ]
    if matched_routes:
        # 按 prefix 长度降序，取最长前缀
        best_route = sorted(matched_routes, key=lambda r: len(r['prefix']), reverse=True)[0]
        return {'kind': 'TRUNK', 'target': digits, 'group': best_route['group']}

    # 4. 检查是否仍然可以构成合法号码（INCOMPLETE）
    # 检查本地号码前缀
    if any(u.startswith(digits) and len(digits) < len(u) for u in users):
        return {'kind': 'INCOMPLETE'}
    
    # 检查路由前缀
    for r in routes:
        if digits.startswith(r['prefix']) and len(digits) < r['length']:
            return {'kind': 'INCOMPLETE'}
        if r['prefix'].startswith(digits) and len(digits) < len(r['prefix']):
            return {'kind': 'INCOMPLETE'}

    # 5. 都不匹配，判定无效
    return {'kind': 'INVALID'}