"""只对已结束呼叫写话单，计费时长从应答开始。"""

from collections import Counter


def make_record(call):
    """话单保存拨出的号码，未应答的通话时长为零。"""
    if call.state != "ENDED":
        raise ValueError("仅能为已结束呼叫生成话单")
    return {
        "call_id": call.call_id,
        "caller": call.caller,
        "callee": call.digits,
        "start_ms": call.start_ms,
        "answer_ms": call.answer_ms,
        "end_ms": call.end_ms,
        "duration_ms": 0 if call.answer_ms is None else call.end_ms - call.answer_ms,
        "reason": call.reason,
        "trunk": call.trunk,
    }

def summarize(calls, records, owners):
    """从呼叫历史、已结束话单和当前资源归属计算统计。"""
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
