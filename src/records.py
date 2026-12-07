"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """按README中的接口约定与验收场景实现。"""
    if call.state != "ENDED":
        raise ValueError("只能为已结束呼叫生成话单")
    if call.end_ms is None:
        raise ValueError("已结束呼叫必须具有结束时间")
    duration = 0 if call.answer_ms is None else call.end_ms - call.answer_ms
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
    """按README中的接口约定与验收场景实现。"""
    call_list = list(calls)
    record_list = list(records)
    attempts = len(call_list)
    answered = sum(call.answer_ms is not None for call in call_list)
    reasons = {}
    for record in record_list:
        reason = record["reason"]
        reasons[reason] = reasons.get(reason, 0) + 1
    return {
        "attempts": attempts,
        "answered": answered,
        "completed": len(record_list),
        "answer_rate": answered / attempts if attempts else 0.0,
        "active": sum(call.state != "ENDED" for call in call_list),
        "trunks_used": sum(key.startswith("trunk:") for key in owners),
        "duration_ms": sum(record["duration_ms"] for record in record_list),
        "reasons": reasons,
    }
