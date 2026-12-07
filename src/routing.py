"""Select local and outbound routes by length and prefix."""


def resolve(digits, caller, users, routes):
    if not digits:
        return {"kind": "INCOMPLETE"}
    if not digits.isascii() or not digits.isdecimal():
        return {"kind": "INVALID"}

    if digits in users:
        kind = "SELF_CALL" if digits == caller else "LOCAL"
        return {"kind": kind, "target": digits}

    matches = (
        route for route in routes
        if len(digits) == route["length"] and digits.startswith(route["prefix"])
    )
    route = max(matches, key=lambda match: len(match["prefix"]), default=None)
    if route is not None:
        return {"kind": "TRUNK", "target": digits, "group": route["group"]}

    if any(number.startswith(digits) for number in users):
        return {"kind": "INCOMPLETE"}
    for route in routes:
        prefix = route["prefix"]
        if len(digits) < route["length"] and (
            prefix.startswith(digits) or digits.startswith(prefix)
        ):
            return {"kind": "INCOMPLETE"}
    return {"kind": "INVALID"}
