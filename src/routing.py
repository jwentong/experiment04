"""按号码长度与最长前缀选择本地或出局路由。"""


def _is_ascii_digits(text):
    """判断字符串是否只包含ASCII数字；空串允许继续收号。"""
    return isinstance(text, str) and all(
        "0" <= character <= "9"
        for character in text
    )


def _route_can_continue(digits, route):
    """判断当前号码是否仍可能补全为该路由的合法号码。"""
    prefix = route["prefix"]
    length = route["length"]

    # 路由前缀自身不能长于完整号码长度。
    if len(prefix) > length:
        return False

    # 已经达到或超过完整号码长度时，不能继续收号。
    if len(digits) >= length:
        return False

    # 当前号码可能仍短于路由前缀，也可能已经包含完整前缀。
    return prefix.startswith(digits) or digits.startswith(prefix)


def resolve(digits, caller, users, routes):
    """分析号码并返回继续收号、本地呼叫或出局路由结果。"""
    users = list(users)
    routes = list(routes)

    # Python的isdigit()会接受全角数字，因此这里显式限制ASCII。
    if not _is_ascii_digits(digits):
        return {"kind": "INVALID"}

    # 完整本地号码的优先级高于出局路由。
    if digits in users:
        if digits == caller:
            return {
                "kind": "SELF_CALL",
                "target": digits,
            }

        return {
            "kind": "LOCAL",
            "target": digits,
        }

    # 找出号码长度和前缀均匹配的完整出局路由。
    matched_routes = [
        route
        for route in routes
        if len(digits) == route["length"]
        and digits.startswith(route["prefix"])
    ]

    if matched_routes:
        # 多条路由同时匹配时选择最长前缀。
        selected_route = max(
            matched_routes,
            key=lambda route: len(route["prefix"]),
        )

        return {
            "kind": "TRUNK",
            "target": digits,
            "group": selected_route["group"],
        }

    # 当前号码是某个本地号码的前缀，可以继续收号。
    if any(user.startswith(digits) for user in users):
        return {"kind": "INCOMPLETE"}

    # 当前号码仍可能补全为某条出局路由，也可以继续收号。
    if any(
        _route_can_continue(digits, route)
        for route in routes
    ):
        return {"kind": "INCOMPLETE"}

    return {"kind": "INVALID"}
