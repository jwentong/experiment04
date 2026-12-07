"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """按README中的接口约定与验收场景实现。"""
    if not isinstance(digits, str) or any(char not in "0123456789" for char in digits):
        return {"kind": "INVALID"}

    user_numbers = [str(user) for user in users]
    if digits in user_numbers:
        kind = "SELF_CALL" if digits == str(caller) else "LOCAL"
        return {"kind": kind, "target": digits}

    complete_routes = [
        route
        for route in routes
        if isinstance(route.get("prefix"), str)
        and isinstance(route.get("length"), int)
        and len(digits) == route["length"]
        and digits.startswith(route["prefix"])
    ]
    if complete_routes:
        route = max(complete_routes, key=lambda item: len(item["prefix"]))
        return {"kind": "TRUNK", "target": digits, "group": route.get("group")}

    if any(number.startswith(digits) for number in user_numbers):
        return {"kind": "INCOMPLETE"}

    for route in routes:
        prefix = route.get("prefix")
        length = route.get("length")
        if not isinstance(prefix, str) or not isinstance(length, int):
            continue
        if len(digits) < length and (prefix.startswith(digits) or digits.startswith(prefix)):
            return {"kind": "INCOMPLETE"}

    return {"kind": "INVALID"}
