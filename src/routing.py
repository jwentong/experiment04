"""本地和前缀路由解析。"""


def resolve(digits, caller, users, routes):
    """根据 README 的规则解析被叫号码，返回路由结果。"""
    digits = str(digits)
    caller = str(caller)

    if digits == caller:
        return {"kind": "SELF_CALL"}

    if digits in users:
        return {"kind": "LOCAL", "target": digits}

    if not digits.isdigit():
        return {"kind": "INVALID"}

    if not caller.isdigit() or len(caller) != 4:
        return {"kind": "INVALID"}

    if len(digits) != 4:
        return {"kind": "INCOMPLETE"}

    matches = [r for r in routes if str(digits).startswith(r["prefix"])]
    if not matches:
        return {"kind": "NO_ROUTE"}

    route = max(matches, key=lambda r: r["length"])
    return {"kind": "TRUNK", "target": digits, "group": route["group"]}
