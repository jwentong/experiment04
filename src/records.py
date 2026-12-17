"""只对已结束呼叫写话单，计费时长从应答开始。"""


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def make_record(call):
    """仅接受 ENDED 呼叫，生成一条话单；否则抛 ValueError。"""
    if _get(call, "state") != "ENDED":
        raise ValueError("call must be ENDED")

    answer_ms = _get(call, "answer_ms")
    end_ms = _get(call, "end_ms")

    if answer_ms is None:
        duration_ms = 0
    else:
        duration_ms = end_ms - answer_ms

    return {
        "call_id": _get(call, "call_id"),
        "caller": _get(call, "caller"),
        "callee": _get(call, "digits"),
        "start_ms": _get(call, "start_ms"),
        "answer_ms": answer_ms,
        "end_ms": end_ms,
        "duration_ms": duration_ms,
        "reason": _get(call, "reason"),
        "trunk": _get(call, "trunk"),
    }


def summarize(calls, records, owners):
    """统计 attempts、answered、completed、answer_rate、active、
    trunks_used、duration_ms、reasons。"""
    calls = list(calls or [])
    records = list(records or [])
    owners = owners or {}

    attempts = len(calls)
    answered = sum(
        1 for c in calls
        if _get(c, "answer_ms") is not None
    )
    completed = len(records)
    active = sum(
        1 for c in calls
        if _get(c, "state") != "ENDED"
    )

    answer_rate = (answered / attempts) if attempts else 0

    trunks_used = sum(
        1 for key in owners
        if str(key).startswith("trunk:")
    )

    duration_ms = sum(
        int(_get(r, "duration_ms", 0) or 0)
        for r in records
    )

    reasons = {}
    for r in records:
        reason = _get(r, "reason")
        reasons[reason] = reasons.get(reason, 0) + 1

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