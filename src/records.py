"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """按README中的接口约定与验收场景实现。"""
    if call.state != "ENDED":
        raise ValueError("只能对 ENDED 状态的呼叫生成话单")
        
    if call.answer_ms is not None:
        duration_ms = call.end_ms - call.answer_ms
    else:
        duration_ms = 0
        
    return {
        "call_id": call.call_id,
        "caller": call.caller,
        "callee": call.digits,
        "start_ms": call.start_ms,
        "answer_ms": call.answer_ms,
        "end_ms": call.end_ms,
        "duration_ms": duration_ms,
        "reason": call.reason,
        "trunk": getattr(call, 'trunk', None)
    }

def summarize(calls, records, owners):
    """按README中的接口约定与验收场景实现。"""
    if isinstance(calls, dict):
        call_list = list(calls.values())
    else:
        call_list = calls

    attempts = len(call_list)
    completed = len(records)
    active = sum(1 for c in call_list if c.state != "ENDED")
    
    # 核心修正：无论是正在通话还是已经结束，只要有 answer_ms 就算接通
    answered = sum(1 for c in call_list if c.answer_ms is not None)
    
    total_duration = sum(r["duration_ms"] for r in records)
    answer_rate = (answered / attempts) if attempts > 0 else 0.0
    trunks_used = sum(1 for k in owners.keys() if k.startswith("trunk:"))
    
    reasons = {}
    for r in records:
        reason = r["reason"]
        if reason:
            reasons[reason] = reasons.get(reason, 0) + 1
            
    return {
        "attempts": attempts,
        "answered": answered,
        "completed": completed,
        "answer_rate": answer_rate,
        "active": active,
        "trunks_used": trunks_used,
        "duration_ms": total_duration,
        "reasons": reasons
    }