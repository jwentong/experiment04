"""按号码长度与最长前缀选择本地或出局路由。"""

_DIGITS='0123456789'

def resolve(digits, caller, users, routes):
    """按README中的接口约定与验收场景实现。"""
    # 只接受ASCII数字；非字符串或含其他字符一律视为非法号码
    if not isinstance(digits,str) or any(ch not in _DIGITS for ch in digits):
        return {'kind':'INVALID'}
    if digits=='':
        return {'kind':'INCOMPLETE'}
    # 完整本地号码优先于任何出局路由
    if digits in users:
        if digits==caller:
            return {'kind':'SELF_CALL','target':digits}
        return {'kind':'LOCAL','target':digits}
    # 出局：长度等于路由length且前缀匹配，取最长前缀
    complete=[r for r in routes
              if isinstance(r,dict) and len(digits)==r.get('length')
              and digits.startswith(r.get('prefix',''))]
    if complete:
        best=max(complete,key=lambda r:len(r['prefix']))
        return {'kind':'TRUNK','target':digits,'group':best['group']}
    # 无完整匹配：仍可能通过继续拨号形成合法号码时返回INCOMPLETE
    if any(isinstance(u,str) and u.startswith(digits) for u in users):
        return {'kind':'INCOMPLETE'}
    for r in routes:
        if not isinstance(r,dict):
            continue
        prefix=r.get('prefix','')
        length=r.get('length',0)
        if len(digits)<length and (digits.startswith(prefix) or prefix.startswith(digits)):
            return {'kind':'INCOMPLETE'}
    return {'kind':'INVALID'}
