"""只对已结束呼叫写话单，计费时长从应答开始。"""


def make_record(call):
    """根据已结束呼叫生成一条话单。"""
    if call.state != "ENDED":
        raise ValueError("只能为已结束呼叫生成话单")

    if call.answer_ms is None:
        duration_ms = 0
    else:
        duration_ms = call.end_ms - call.answer_ms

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
    """汇总呼叫尝试、应答、完成、资源占用和结束原因。"""
    calls = list(calls)
    records = list(records)

    attempts = len(calls)
    answered = sum(
        1
        for call in calls
        if call.answer_ms is not None
    )
    completed = len(records)
    active = sum(
        1
        for call in calls
        if call.state != "ENDED"
    )
    trunks_used = sum(
        1
        for key in owners
        if key.startswith("trunk:")
    )
    duration_ms = sum(
        record["duration_ms"]
        for record in records
    )

    reasons = {}
    for record in records:
        reason = record["reason"]
        reasons[reason] = reasons.get(reason, 0) + 1

    if attempts == 0:
        answer_rate = 0.0
    else:
        answer_rate = answered / attempts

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
