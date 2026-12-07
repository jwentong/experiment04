"""按号码长度与最长前缀选择本地或出局路由。"""


def resolve(digits, caller, users, routes):
    """返回当前收号结果，完整分机号优先于出局路由。"""
    by_prefix = {}
    for route in routes:
        key = (route["prefix"], route["length"])
        if key in by_prefix:
            raise ValueError("出局路由的前缀和号码长度不能重复")
        by_prefix[key] = route["group"]

    if digits == "":
        return {"kind": "INCOMPLETE"}
    if not isinstance(digits, str) or not (digits.isascii() and digits.isdigit()):
        return {"kind": "INVALID"}
    if digits in users:
        kind = "SELF_CALL" if digits == caller else "LOCAL"
        return {"kind": kind, "target": digits}

    partial = any(number.startswith(digits) for number in users)
    matches = []
    for (prefix, length), group in by_prefix.items():
        if len(digits) == length and digits.startswith(prefix):
            matches.append((len(prefix), group))
        elif len(digits) < length and len(prefix) <= length:
            if prefix.startswith(digits) or digits.startswith(prefix):
                partial = True

    if matches:
        _, group = max(matches)
        return {"kind": "TRUNK", "target": digits, "group": group}
    return {"kind": "INCOMPLETE" if partial else "INVALID"}
