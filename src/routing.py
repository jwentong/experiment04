"""按号码长度与最长前缀选择本地或出局路由。"""


def _as_str(value):
    return "" if value is None else str(value)


def _is_ascii_digits(text):
    return bool(text) and all("0" <= ch <= "9" for ch in text)


def _normalize_users(users):
    """兼容 set/list/tuple/dict，以及元素是号码或带 number 字段的对象。"""
    if not users:
        return set()

    if isinstance(users, dict):
        return {str(k) for k in users.keys()}

    result = set()
    for user in users:
        if isinstance(user, dict):
            for key in ("number", "digits", "id", "target", "user", "name"):
                if key in user:
                    result.add(str(user[key]))
                    break
        elif hasattr(user, "number"):
            result.add(str(user.number))
        elif hasattr(user, "digits"):
            result.add(str(user.digits))
        else:
            result.add(str(user))
    return result


def _normalize_routes(routes):
    """
    将 routes 规范化为：
    [{"prefix": "9", "length": 4, "group": "OUT"}, ...]

    兼容 list[dict]、单 dict、dict[prefix -> dict] 和带属性的路由对象。
    """
    if not routes:
        return []

    items = []

    if isinstance(routes, dict):
        # 单条路由 dict，例如 {"prefix": "9", "length": 4, "group": "OUT"}
        if any(k in routes for k in ("prefix", "length", "group")):
            items = [routes]
        else:
            # 例如 {"9": {"length": 4, "group": "OUT"}}
            for prefix_key, cfg in routes.items():
                if isinstance(cfg, dict):
                    route = dict(cfg)
                    route.setdefault("prefix", prefix_key)
                    route.setdefault("group", "OUT")
                    items.append(route)
                elif isinstance(cfg, (list, tuple)):
                    for sub in cfg:
                        if isinstance(sub, dict):
                            route = dict(sub)
                            route.setdefault("prefix", prefix_key)
                            route.setdefault("group", "OUT")
                            items.append(route)
    else:
        items = list(routes)

    normalized = []
    for route in items:
        if isinstance(route, dict):
            prefix = route.get("prefix")
            length = route.get("length")
            group = route.get("group")
        elif hasattr(route, "prefix"):
            prefix = getattr(route, "prefix")
            length = getattr(route, "length", None)
            group = getattr(route, "group", None)
        elif isinstance(route, (list, tuple)) and len(route) >= 2:
            prefix, length = route[0], route[1]
            group = route[2] if len(route) >= 3 else None
        else:
            continue

        if prefix is None:
            continue

        prefix = str(prefix)
        if length is None:
            length = len(prefix)

        try:
            length = int(length)
        except (TypeError, ValueError):
            continue

        normalized.append(
            {
                "prefix": prefix,
                "length": length,
                "group": "OUT" if group is None else str(group),
            }
        )

    return normalized


def _could_be_valid_prefix(digits, users, routes):
    """判断当前 digits 是否仍可能继续收号形成合法本地号码或路由号码。"""
    # 本地号码前缀：例如 users 有 1001，digits="10"
    for user in users:
        if len(user) > len(digits) and user.startswith(digits):
            return True

    # 路由前缀：例如 route prefix=9, length=4，digits="9" 或 "90"
    for route in routes:
        prefix = route["prefix"]
        length = route["length"]

        if len(digits) < length:
            # digits 已经包含路由前缀，但还没到 length
            if digits.startswith(prefix):
                return True
            # digits 仍是路由前缀的前缀，例如 prefix="90", digits="9"
            if prefix.startswith(digits):
                return True

    return False


def resolve(digits, caller, users, routes):
    """按 README 中的接口约定与验收场景实现号码分析。"""
    digits = _as_str(digits)
    caller = _as_str(caller)

    # 空串：继续收号
    if digits == "":
        return {"kind": "INCOMPLETE"}

    # 仅接受 ASCII 数字
    if not _is_ascii_digits(digits):
        return {"kind": "INVALID"}

    user_set = _normalize_users(users)
    route_list = _normalize_routes(routes)

    # 1. 完整本地号码优先
    if digits in user_set:
        if digits == caller:
            return {"kind": "SELF_CALL", "target": digits}
        return {"kind": "LOCAL", "target": digits}

    # 2. 完整路由匹配：长度等于 length 且前缀匹配，选最长前缀
    best_route = None
    for route in route_list:
        if len(digits) == route["length"] and digits.startswith(route["prefix"]):
            if best_route is None or len(route["prefix"]) > len(best_route["prefix"]):
                best_route = route

    if best_route is not None:
        return {
            "kind": "TRUNK",
            "target": digits,
            "group": best_route["group"],
        }

    # 3. 无完整匹配，但仍是合法前缀：继续收号
    if _could_be_valid_prefix(digits, user_set, route_list):
        return {"kind": "INCOMPLETE"}

    # 4. 否则非法
    return {"kind": "INVALID"}