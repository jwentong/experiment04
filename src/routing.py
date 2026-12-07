"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """完整本地号优先，其次匹配同长度的最长出局前缀。"""
    if digits == "":
        return {"kind": "INCOMPLETE"}
    if not isinstance(digits, str) or not (digits.isascii() and digits.isdigit()):
        return {"kind": "INVALID"}
    if digits in users:
        return {"kind": "SELF_CALL" if digits == caller else "LOCAL", "target": digits}

    seen = set()
    matches = []
    partial = any(user.startswith(digits) for user in users)
    for route in routes:
        prefix, length = route["prefix"], route["length"]
        key = (prefix, length)
        if key in seen:
            raise ValueError("重复配置的出局前缀与号码长度")
        seen.add(key)
        if len(digits) == length and digits.startswith(prefix):
            matches.append(route)
        elif len(digits) < length and (digits.startswith(prefix) or prefix.startswith(digits)):
            partial = True

    if matches:
        route = max(matches, key=lambda candidate: len(candidate["prefix"]))
        return {"kind": "TRUNK", "target": digits, "group": route["group"]}
    return {"kind": "INCOMPLETE" if partial else "INVALID"}
