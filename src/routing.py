"""本地和前缀路由解析。"""


def resolve(digits, caller, users, routes):
    """根据 README 的规则解析被叫号码，返回路由结果。"""
    digits = str(digits)
    caller = str(caller)
    users = [str(u) for u in users]
    ascii_digits = lambda value: bool(value) and value.isascii() and value.isdigit()

    if not caller.isascii() or not caller.isdigit() or len(caller) != 4:
        return {"kind": "INVALID"}

    if digits == "":
        return {"kind": "INCOMPLETE"}

    if not all(ord(ch) >= ord("0") and ord(ch) <= ord("9") for ch in digits):
        return {"kind": "INVALID"}

    if digits == caller:
        return {"kind": "SELF_CALL"}

    if digits in users:
        return {"kind": "LOCAL", "target": digits}

    complete_routes = [
        route for route in routes
        if str(route["prefix"]).isascii()
        and str(route["prefix"]).isdigit()
        and len(digits) == int(route["length"])
        and digits.startswith(str(route["prefix"]))
    ]
    if complete_routes:
        route = max(complete_routes, key=lambda r: len(str(r["prefix"])))
        return {"kind": "TRUNK", "target": digits, "group": route["group"]}

    local_possible = any(
        len(digits) < len(user) and user.startswith(digits)
        for user in users
    )
    route_possible = any(
        str(route["prefix"]).isascii()
        and str(route["prefix"]).isdigit()
        and (
            (len(digits) < int(route["length"]) and digits.startswith(str(route["prefix"])))
            or (len(digits) < int(route["length"]) and str(route["prefix"]).startswith(digits))
        )
        for route in routes
    )
    if local_possible or route_possible:
        return {"kind": "INCOMPLETE"}

    return {"kind": "INVALID"}
