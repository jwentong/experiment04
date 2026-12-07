"""Build ended-call records and aggregate current exchange statistics."""

from collections import Counter


def make_record(call):
    if call.state != "ENDED":
        raise ValueError("Only ended calls can be recorded")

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
    attempts = len(calls)
    answered = sum(call.answer_ms is not None for call in calls)
    return {
        "attempts": attempts,
        "answered": answered,
        "completed": len(records),
        "answer_rate": answered / attempts if attempts else 0.0,
        "active": sum(call.state != "ENDED" for call in calls),
        "trunks_used": sum(key.startswith("trunk:") for key in owners),
        "duration_ms": sum(record["duration_ms"] for record in records),
        "reasons": dict(Counter(record["reason"] for record in records)),
    }
