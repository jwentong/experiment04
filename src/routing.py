"""按号码长度与最长前缀选择本地或出局路由。"""

def resolve(digits, caller, users, routes):
    """按README中的接口约定与验收场景实现。"""
    # 非法字符：非空且不全是数字
    if digits != "" and not digits.isdigit():
        return {"kind": "INVALID"}

    # 完整本地号码优先
    if digits in users:
        if digits == caller:
            return {"kind": "SELF_CALL", "target": digits}
        else:
            return {"kind": "LOCAL", "target": digits}

    # 路由匹配：前缀匹配 + 长度等于length 才算命中
    candidates = []
    for rt in routes:
        pre = rt["prefix"]
        L = rt["length"]
        if len(digits) == L and digits.startswith(pre):
            candidates.append(rt)

    if candidates:
        # 选前缀字符串最长的（最长前缀匹配）
        best = max(candidates, key=lambda x: len(x["prefix"]))
        return {
            "kind": "TRUNK",
            "target": digits,
            "group": best["group"]
        }

    # 判断是否还能继续收号 INCOMPLETE
    can_extend = False
    # 情况1：有可能补成本地号码
    for u in users:
        if u.startswith(digits):
            can_extend = True
            break
    # 情况2：有可能补成某条路由（长度还不够，且前缀方向一致）
    if not can_extend:
        for rt in routes:
            pre = rt["prefix"]
            L = rt["length"]
            common = min(len(digits), len(pre))
            # 前缀能对上，且当前号码长度小于路由总长度 → 还可以继续输
            if digits[:common] == pre[:common] and len(digits) < L:
                can_extend = True
                break
    if can_extend:
        return {"kind": "INCOMPLETE"}

    return {"kind": "INVALID"}
