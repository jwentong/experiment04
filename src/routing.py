"""按号码长度与最长前缀选择本地或出局路由。"""


def resolve(digits, caller, users, routes):
    """分析号码，返回INCOMPLETE、INVALID、SELF_CALL、LOCAL或TRUNK。"""
    if not isinstance(digits, str) or any(char < "0" or char > "9" for char in digits):
        return {"kind": "INVALID"}
    if not digits:
        return {"kind": "INCOMPLETE"}

    user_numbers = users.keys() if hasattr(users, "keys") else users
    normalized_users = [str(user) for user in user_numbers]

    for user in normalized_users:
        if digits == user:
            if digits == str(caller):
                return {"kind": "SELF_CALL", "target": user}
            return {"kind": "LOCAL", "target": user}

    matching_routes = [
        route
        for route in routes
        if isinstance(route.get("length"), int)
        and len(digits) == route["length"]
        and digits.startswith(str(route.get("prefix", "")))
    ]
    if matching_routes:
        route = max(matching_routes, key=lambda item: len(str(item.get("prefix", ""))))
        return {
            "kind": "TRUNK",
            "target": digits,
            "group": route["group"],
        }

    if any(user.startswith(digits) for user in normalized_users):
        return {"kind": "INCOMPLETE"}

    for route in routes:
        prefix = str(route.get("prefix", ""))
        length = route.get("length")
        if not isinstance(length, int) or len(digits) >= length:
            continue
        if prefix.startswith(digits) or digits.startswith(prefix):
            return {"kind": "INCOMPLETE"}

    return {"kind": "INVALID"}
