"""按号码长度与最长前缀选择本地或出局路由。"""


def resolve(digits, caller, users, routes):
    # 1) 空串：继续收号
    if digits == "":
        return {"kind": "INCOMPLETE"}

    # 2) 只接受 ASCII 数字
    if not digits.isascii() or not digits.isdigit():
        return {"kind": "INVALID"}

    # 3) 完整本地号（优先于路由）
    if digits in users:
        if digits == caller:
            return {"kind": "SELF_CALL", "target": digits}
        return {"kind": "LOCAL", "target": digits}

    # 4) 完整路由：长度必须等于 length，且在候选里选最长前缀
    matched = [
        r for r in routes
        if len(digits) == r["length"] and digits.startswith(r["prefix"])
    ]
    if matched:
        best = max(matched, key=lambda r: len(r["prefix"]))
        return {"kind": "TRUNK", "target": digits, "group": best["group"]}

    # 5) 还能继续收号 → INCOMPLETE
    #   5a) 某个本地号码以 digits 为前缀
    for u in users:
        if u.startswith(digits):
            return {"kind": "INCOMPLETE"}
    #   5b) 某条路由下仍可能拼出合法号码
    for r in routes:
        if len(digits) < r["length"] and (
            digits.startswith(r["prefix"]) or r["prefix"].startswith(digits)
        ):
            return {"kind": "INCOMPLETE"}

    # 6) 否则非法
    return {"kind": "INVALID"}
