"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """按README中的接口约定与验收场景实现。"""
    if digits and not (digits.isascii() and digits.isdigit()):
        return {"kind": "INVALID"}
        
    if digits in users:
        if digits == caller:
            return {"kind": "SELF_CALL", "target": digits}
        return {"kind": "LOCAL", "target": digits}

    if isinstance(routes, list):
        route_list = routes
    else:
        route_list = [{"prefix": k, **v} for k, v in routes.items()]

    matched_route = None
    max_prefix_len = -1

    for r in route_list:
        prefix = str(r["prefix"])
        length = int(r["length"])
        if digits.startswith(prefix) and len(digits) == length:
            if len(prefix) > max_prefix_len:
                max_prefix_len = len(prefix)
                matched_route = r

    if matched_route:
        return {"kind": "TRUNK", "target": digits, "group": matched_route["group"]}

    for u in users:
        if str(u).startswith(digits):
            return {"kind": "INCOMPLETE"}
            
    for r in route_list:
        prefix = str(r["prefix"])
        length = int(r["length"])
        if prefix.startswith(digits) and len(digits) < length:
            return {"kind": "INCOMPLETE"}
        if digits.startswith(prefix) and len(digits) < length:
            return {"kind": "INCOMPLETE"}

    return {"kind": "INVALID"}