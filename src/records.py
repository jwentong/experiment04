"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """把 ENDED 状态的 Call 转换为一句话单；未结束呼叫抛 ValueError。"""
    if call.state != "ENDED":
        raise ValueError("只有 ENDED 呼叫才能生成话单")
    if call.answer_ms is not None and call.end_ms is not None:
        duration = call.end_ms - call.answer_ms
    else:
        duration = 0
    return {
        "call_id": call.call_id,
        "caller": call.caller,
        "callee": call.digits,
        "start_ms": call.start_ms,
        "answer_ms": call.answer_ms,
        "end_ms": call.end_ms,
        "duration_ms": duration,
        "reason": call.reason,
        "trunk": call.trunk,
    }

def summarize(calls, records, owners):
    """统计尝试数、应答数、完成数、接通率、活动数、占用中继数、总时长与结束原因。"""
    calls = list(calls)
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    completed = len(records)
    answer_rate = (answered / attempts) if attempts else 0.0
    active = sum(1 for c in calls if c.state != "ENDED")
    trunks_used = sum(1 for k in owners if str(k).startswith("trunk:"))
    duration_ms = sum(int(r.get("duration_ms", 0)) for r in records)
    reasons = {}
    for r in records:
        reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
    return {
        "attempts": attempts,
        "answered": answered,
        "completed": completed,
        "answer_rate": answer_rate,
        "active": active,
        "trunks_used": trunks_used,
        "duration_ms": duration_ms,
        "reasons": reasons,
    }
