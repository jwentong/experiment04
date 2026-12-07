"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """将一个已结束呼叫转换为话单。"""
    if call.state != "ENDED":
        raise ValueError("只能为已结束呼叫生成话单")
    if call.end_ms is None:
        raise ValueError("已结束呼叫必须有end_ms")
    duration_ms = (
        call.end_ms - call.answer_ms
        if call.answer_ms is not None
        else 0
    )
    return {
        "call_id": call.call_id,
        "caller": call.caller,
        "callee": call.digits,
        "start_ms": call.start_ms,
        "answer_ms": call.answer_ms,
        "end_ms": call.end_ms,
        "duration_ms": duration_ms,
        "reason": call.reason,
        "trunk": call.trunk,
    }

def summarize(calls, records, owners):
    """统计Project中的呼叫、话单与当前中继占用。"""
    calls = list(calls)
    attempts = len(calls)
    answered = sum(call.answer_ms is not None for call in calls)
    completed = sum(call.state == "ENDED" for call in calls)
    active = attempts - completed
    reasons = {}
    for call in calls:
        if call.state == "ENDED" and call.reason:
            reasons[call.reason] = reasons.get(call.reason, 0) + 1

    return {
        "attempts": attempts,
        "answered": answered,
        "completed": completed,
        "answer_rate": answered / attempts if attempts else 0.0,
        "active": active,
        "trunks_used": sum(key.startswith("trunk:") for key in owners),
        "duration_ms": sum(record["duration_ms"] for record in records),
        "reasons": reasons,
    }
