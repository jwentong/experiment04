"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """生成单条话单记录；仅已结束呼叫可生成，活跃呼叫抛出ValueError"""
    if call.state != "ENDED":
        raise ValueError("仅已结束的呼叫可以生成话单")
    
    duration = 0
    if call.answer_ms is not None and call.end_ms is not None:
        duration = call.end_ms - call.answer_ms
    
    trunk = getattr(call, "trunk", None)
    if trunk:
        # 中继呼叫：话单被叫留空
        callee = None
    elif call.callee is not None:
        # 已确定被叫（振铃、取消、无应答、网络故障等）
        callee = call.callee
    elif call.answer_ms is not None:
        # 已应答但未记录被叫对象时，用拨号号码兜底
        callee = call.digits
    else:
        # 未接通也未定被叫（忙、无效号、超时、无路由）
        callee = None
    
    return {
        "call_id": call.call_id,
        "caller": call.caller,
        "callee": callee,
        "start_ms": call.start_ms,
        "answer_ms": call.answer_ms,
        "end_ms": call.end_ms,
        "reason": call.reason,
        "trunk": trunk,
        "duration_ms": duration
    }


def summarize(calls, records, pool_owners):
    """生成运行统计指标"""
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    completed = sum(1 for c in calls if c.state == "ENDED")
    answer_rate = answered / attempts if attempts > 0 else 0.0
    # active：已占用资源、且不处于振铃阶段的呼叫数
    # （振铃阶段已占用户线资源但尚未通话，不计入 active）
    owner_calls = set(pool_owners.values()) if pool_owners else set()
    active = sum(1 for c in calls if c.state != "RINGING" and c.call_id in owner_calls)
    trunks_used = sum(1 for k in pool_owners if k.startswith("trunk:"))
    total_duration = sum(r["duration_ms"] for r in records)

    reasons = {}
    for c in calls:
        if c.reason:
            reasons[c.reason] = reasons.get(c.reason, 0) + 1

    return {
        "attempts": attempts,
        "answered": answered,
        "completed": completed,
        "answer_rate": answer_rate,
        "active": active,
        "trunks_used": trunks_used,
        "duration_ms": total_duration,
        "reasons": reasons
    }
