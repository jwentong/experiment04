"""按号码长度与最长前缀选择本地或出局路由。"""


def resolve(digits, caller, users, routes):
    """分析当前已收到的号码。

    完整本地号码优先于出局路由。只有号码长度达到路由声明长度时才完成
    出局匹配；尚未收满但仍可能形成本地区号或出局号码时返回 INCOMPLETE。
    """
    if not isinstance(digits, str) or any(ch < "0" or ch > "9" for ch in digits):
        return {"kind": "INVALID"}

    user_numbers = {str(number) for number in users}
    caller = str(caller)

    seen = set()
    normalized_routes = []
    for route in routes:
        prefix = str(route.get("prefix", ""))
        length = route.get("length")
        group = str(route.get("group", ""))
        if not prefix or any(ch < "0" or ch > "9" for ch in prefix):
            raise ValueError("路由前缀必须是ASCII数字")
        if not isinstance(length, int) or length < len(prefix):
            raise ValueError("路由长度必须是覆盖前缀的正整数")
        key = (prefix, length)
        if key in seen:
            raise ValueError("路由前缀和长度不得重复")
        seen.add(key)
        normalized_routes.append((prefix, length, group))

    if digits in user_numbers:
        if digits == caller:
            return {"kind": "SELF_CALL", "target": caller}
        return {"kind": "LOCAL", "target": digits}

    candidates = [
        (prefix, group)
        for prefix, length, group in normalized_routes
        if len(digits) == length and digits.startswith(prefix)
    ]
    if candidates:
        prefix, group = max(candidates, key=lambda item: len(item[0]))
        return {"kind": "TRUNK", "target": digits, "group": group}

    if not digits:
        return {"kind": "INCOMPLETE"}

    for user_number in user_numbers:
        if user_number.startswith(digits):
            return {"kind": "INCOMPLETE"}

    for prefix, length, _group in normalized_routes:
        if len(digits) >= length:
            continue
        if prefix.startswith(digits) or digits.startswith(prefix):
            return {"kind": "INCOMPLETE"}

    return {"kind": "INVALID"}
