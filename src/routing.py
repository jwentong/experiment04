"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    users = set(users)
    # 只接受 ASCII 数字，全角数字或字母一律非法。
    if digits and (not digits.isascii() or not digits.isdigit()):
        return {'kind': 'INVALID'}
    # 优先完整本地号码；同号拨给自己即 SELF_CALL。
    if digits in users:
        return {'kind': 'SELF_CALL' if digits == caller else 'LOCAL', 'target': digits}
    # 其次在长度吻合且前缀匹配的配置路由中，取最长前缀。
    length = len(digits)
    candidates = [r for r in routes if r['length'] == length and digits.startswith(r['prefix'])]
    if candidates:
        route = max(candidates, key=lambda r: len(r['prefix']))
        return {'kind': 'TRUNK', 'target': digits, 'group': route['group']}
    # 无完整匹配：仍可能延伸成本地号码或收满路由前缀时继续收号，否则非法。
    if any(u.startswith(digits) for u in users) or \
            any(length < r['length'] and digits.startswith(r['prefix']) for r in routes):
        return {'kind': 'INCOMPLETE'}
    return {'kind': 'INVALID'}
