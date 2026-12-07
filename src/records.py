"""只对已结束呼叫写话单，计费时长从应答开始。"""


def make_record(call):
    if call.state != "ENDED":
        raise ValueError("only ENDED calls can be recorded")

    answered = call.answer_ms is not None
    return {
        "call_id": call.call_id,
        "caller": call.caller,
        "callee": call.digits,
        "start_ms": call.start_ms,
        "answer_ms": call.answer_ms if answered else None,
        "end_ms": call.end_ms,
        "duration_ms": (call.end_ms - call.answer_ms) if answered else 0,
        "reason": call.reason,
        "trunk": call.trunk,
    }


def summarize(calls, records, owners):
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    completed = sum(1 for c in calls if c.state == "ENDED")
    active = attempts - completed

    answer_rate = (answered / attempts) if attempts > 0 else 0

    trunks_used = len({k for k in owners if k.startswith("trunk:")})

    duration_ms = sum(r["duration_ms"] for r in records)

    reasons = {}
    for r in records:
        reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1

    return {
        "attempts": attempts,
        "answered": answered,
        "completed": completed,
        "active": active,
        "answer_rate": answer_rate,
        "trunks_used": trunks_used,
        "duration_ms": duration_ms,
        "reasons": reasons,
    }