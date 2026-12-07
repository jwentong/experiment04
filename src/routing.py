"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """返回 {'kind': ...}。

    规则：
    - 只接受 ASCII 数字，否则 INVALID；
    - 空串 INCOMPLETE；
    - 完整本地号码：等于主叫为 SELF_CALL，否则 LOCAL（带 target）；
    - 完整出局号码：前缀匹配且长度等于 length 的路由中取最长前缀，TRUNK（带 target、group）；
    - 仍可能继续收成合法号码则 INCOMPLETE，否则 INVALID。
    """
    if not isinstance(digits, str) or any(ch not in "0123456789" for ch in digits):
        return {"kind": "INVALID"}
    if digits == "":
        return {"kind": "INCOMPLETE"}

    # 1) 完整本地号码优先
    if digits == caller:
        return {"kind": "SELF_CALL", "target": digits}
    if digits in users:
        return {"kind": "LOCAL", "target": digits}

    # 2) 完整出局号码：长度等于 length 且匹配前缀，取最长前缀
    best = None
    for r in routes:
        if len(digits) == r["length"] and digits.startswith(r["prefix"]):
            if best is None or len(r["prefix"]) > len(best["prefix"]):
                best = r
    if best is not None:
        return {"kind": "TRUNK", "target": digits, "group": best["group"]}

    # 3) 仍可能形成合法号码 -> INCOMPLETE
    if any(u.startswith(digits) for u in users):
        return {"kind": "INCOMPLETE"}
    for r in routes:
        if len(digits) <= r["length"] and (
            digits.startswith(r["prefix"]) or r["prefix"].startswith(digits)
        ):
            return {"kind": "INCOMPLETE"}
    return {"kind": "INVALID"}
