"""按号码长度与最长前缀选择本地或出局路由。"""
DIGITS='0123456789'

def _only_digits(digits):
    return isinstance(digits,str) and all(ch in DIGITS for ch in digits)

def _route_match(digits,routes):
    """只接受“前缀匹配且长度恰好等于路由长度”的路由，多个命中取最长前缀。"""
    best=None
    for route in routes:
        prefix=str(route.get('prefix',''));length=route.get('length')
        if not prefix or not isinstance(length,int):continue
        if len(digits)==length and digits.startswith(prefix):
            if best is None or len(prefix)>len(str(best.get('prefix',''))):best=route
    return best

def _viable(digits,users,routes):
    """当前号码还不成立，但继续收号仍可能形成合法号码。"""
    for user in users:
        if len(user)>len(digits) and user.startswith(digits):return True
    for route in routes:
        prefix=str(route.get('prefix',''));length=route.get('length')
        if not prefix or not isinstance(length,int):continue
        if len(digits)<length and (prefix.startswith(digits) or digits.startswith(prefix)):return True
    return False

def resolve(digits,caller,users,routes):
    """返回 {'kind':...} 字典；LOCAL/SELF_CALL 带 target，TRUNK 带 target 与 group。"""
    if not _only_digits(digits):return {'kind':'INVALID'}
    users=list(users);routes=list(routes or [])
    if digits=='':
        return {'kind':'INCOMPLETE'} if _viable(digits,users,routes) else {'kind':'INVALID'}
    if digits in users:
        return {'kind':'SELF_CALL','target':digits} if digits==caller else {'kind':'LOCAL','target':digits}
    route=_route_match(digits,routes)
    if route is not None:return {'kind':'TRUNK','target':digits,'group':route.get('group')}
    return {'kind':'INCOMPLETE'} if _viable(digits,users,routes) else {'kind':'INVALID'}
