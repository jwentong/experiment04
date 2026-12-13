# -*- coding: utf-8 -*-
"""话单与运行统计（实验四，10 分）。"""

ENDED = "ENDED"
TRUNK_PREFIX = "trunk:"


def _field(obj, *names, default=None):
    for name in names:
        if isinstance(obj, dict):
            if name in obj:
                return obj[name]
        elif hasattr(obj, name):
            return getattr(obj, name)
    return default


def make_record(call):
    """仅接受 ENDED 呼叫。未应答时 answer_ms=None、duration_ms=0。"""
    state = _field(call, "state")
    if state != ENDED:
        raise ValueError("make_record 只接受 ENDED 呼叫，当前为 %r" % (state,))

    end_ms = _field(call, "end_ms")
    answer_ms = _field(call, "answer_ms")
    if answer_ms is None:
        duration_ms = 0
    else:
        duration_ms = int((end_ms if end_ms is not None else answer_ms) - answer_ms)

    return {
        "call_id": _field(call, "call_id"),
        "caller": _field(call, "caller"),
        "callee": _field(call, "digits", "callee"),   # 拨打的 digits
        "start_ms": _field(call, "start_ms"),
        "answer_ms": None if answer_ms is None else int(answer_ms),
        "end_ms": None if end_ms is None else int(end_ms),
        "duration_ms": duration_ms,
        "reason": _field(call, "reason"),
        "trunk": _field(call, "trunk"),
    }


def summarize(calls, records, owners):
    """统计 attempts / answered / completed / answer_rate / active /
    trunks_used / duration_ms / reasons。

    与 Kernel.snapshot 的调用方式一致：
    summarize(calls, records, owners)
    """
    calls = list(calls or [])
    records = list(records or [])
    owners = dict(owners or {})

    live = [c for c in calls if _field(c, "state") != ENDED]
    attempts = len(calls)
    answered = sum(1 for c in calls if _field(c, "answer_ms") is not None)

    reasons = {}
    for record in records:
        reason = _field(record, "reason")
        if reason:
            reasons[reason] = reasons.get(reason, 0) + 1

    return {
        "attempts": attempts,
        "answered": answered,
        "completed": len(records),
        "answer_rate": (float(answered) / attempts) if attempts else 0.0,
        "active": len(live),
        "trunks_used": sum(1 for key in owners if str(key).startswith(TRUNK_PREFIX)),
        "duration_ms": sum(int(_field(r, "duration_ms") or 0) for r in records),
        "reasons": reasons,
    }