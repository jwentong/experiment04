"""CDR 生成与统计摘要。"""


def make_record(call):
    """对已结束的呼叫生成单条通话详情记录。"""
    if call.state not in ("ENDED", "ENDED_CANCELED"):
        raise ValueError("only ended calls can make records")

    duration_ms = 0
    if call.answer_ms is not None:
        end_ms = call.end_ms if call.end_ms is not None else call.start_ms
        duration_ms = max(0, end_ms - call.answer_ms)

    callee = getattr(call, "callee", None)
    if callee is None:
        callee = getattr(call, "called", None)
    if callee is None:
        callee = call.digits

    return {
        "call_id": call.call_id,
        "caller": call.caller,
        "callee": callee,
        "start_ms": call.start_ms,
        "answer_ms": call.answer_ms,
        "end_ms": call.end_ms,
        "duration_ms": duration_ms,
        "reason": call.reason,
        "trunk": call.trunk,
    }


def summarize(calls, records, owners):
    """汇总实验统计数据。"""
    attempts = len(calls)
    answered = sum(1 for call in calls if call.answer_ms is not None)
    completed = sum(1 for call in calls if call.state in ("ENDED", "ENDED_CANCELED"))
    active = sum(1 for call in calls if call.state not in ("ENDED", "ENDED_CANCELED"))

    duration_ms = sum(record.get("duration_ms", 0) for record in records)
    reasons = {}
    for record in records:
        reason = record.get("reason", "")
        if reason:
            reasons[reason] = reasons.get(reason, 0) + 1

    trunks_used = len({key for key in owners if str(key).startswith("trunk:")})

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
