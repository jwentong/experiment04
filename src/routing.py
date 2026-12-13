# -*- coding: utf-8 -*-
"""号码分析与最长前缀路由（实验四，10 分）。

resolve(digits, caller, users, routes) -> dict
    kind: INCOMPLETE / INVALID / SELF_CALL / LOCAL / TRUNK
    LOCAL、SELF_CALL 带 target；TRUNK 带 target 和 group
"""

INCOMPLETE = "INCOMPLETE"
INVALID = "INVALID"
SELF_CALL = "SELF_CALL"
LOCAL = "LOCAL"
TRUNK = "TRUNK"

_DIGITS = frozenset("0123456789")


def _field(obj, *names, default=None):
    for name in names:
        if isinstance(obj, dict):
            if name in obj:
                return obj[name]
        elif hasattr(obj, name):
            return getattr(obj, name)
    return default


def local_numbers(users):
    """把 users（字典或列表，元素可为数字/字典/对象）统一成本地号码集合。"""
    numbers = set()
    items = users.items() if isinstance(users, dict) else [(None, u) for u in (users or [])]
    for key, value in items:
        if isinstance(value, dict):
            num = value.get("number", value.get("extension", key))
        else:
            num = getattr(value, "number", getattr(value, "extension", key))
            if num is None:
                num = value
        if num is not None:
            numbers.add(str(num))
    return numbers


def route_table(routes):
    """规范化路由表：[(prefix, length, group), ...]"""
    table = []
    for route in routes or []:
        prefix = str(_field(route, "prefix", default=""))
        length = int(_field(route, "length", default=0))
        group = _field(route, "group", default="OUT")
        if prefix:
            table.append((prefix, length, group))
    return table


def resolve(digits, caller, users, routes):
    digits = "" if digits is None else str(digits)
    caller = None if caller is None else str(caller)
    numbers = local_numbers(users)
    table = route_table(routes)

    # 1) 只接受 ASCII 数字
    for ch in digits:
        if ch not in _DIGITS:
            return {"kind": INVALID}

    # 2) 空串继续收号
    if digits == "":
        return {"kind": INCOMPLETE}

    # 3) 完整本地号码优先
    if digits in numbers:
        if caller is not None and digits == caller:
            return {"kind": SELF_CALL, "target": digits}
        return {"kind": LOCAL, "target": digits}

    # 4) 路由：前缀匹配且长度等于 length，取最长前缀
    best = None
    for prefix, length, group in table:
        if len(digits) == length and digits.startswith(prefix):
            if best is None or len(prefix) > len(best[0]):
                best = (prefix, group)
    if best is not None:
        return {"kind": TRUNK, "target": digits, "group": best[1]}

    # 5) 仍可能形成合法号码 -> INCOMPLETE
    for number in numbers:
        if number.startswith(digits):
            return {"kind": INCOMPLETE}
    for prefix, length, _group in table:
        if len(digits) <= length and digits.startswith(prefix):
            return {"kind": INCOMPLETE}

    return {"kind": INVALID}