"""只对已结束呼叫写话单，计费时长从应答开始。"""


def make_record(call):
    """把已结束的呼叫转换为一条可序列化话单。"""
    if call.state != "ENDED":
        raise ValueError("只有ENDED呼叫可以生成话单")
    if call.end_ms is None:
        raise ValueError("已结束呼叫必须具有end_ms")

    answered = call.answer_ms is not None
    duration = call.end_ms - call.answer_ms if answered else 0
    if duration < 0:
        raise ValueError("呼叫时长不能为负")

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
    """汇总一次运行的呼叫尝试、接通、活动和资源占用。"""
    calls = list(calls)
    records = list(records)
    attempts = len(calls)
    answered = sum(call.answer_ms is not None for call in calls)
    completed = sum(call.state == "ENDED" for call in calls)
    active = sum(call.state != "ENDED" for call in calls)
    trunks_used = sum(str(key).startswith("trunk:") for key in owners)
    duration_ms = sum(int(record.get("duration_ms", 0)) for record in records)

    reasons = {}
    for record in records:
        reason = record.get("reason", "")
        if reason:
            reasons[reason] = reasons.get(reason, 0) + 1

    return {
        "attempts": attempts,
        "answered": answered,
        "completed": completed,
        "answer_rate": answered / attempts if attempts else 0.0,
        "active": active,
        "trunks_used": trunks_used,
        "duration_ms": duration_ms,
        "reasons": reasons,
    }
