"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    if call.state != 'ENDED':
        raise ValueError('只能为已结束的呼叫生成话单')
    
    duration = 0
    if call.answer_ms is not None:
        duration = call.end_ms - call.answer_ms
        
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': call.digits,  # 字段为拨打的 digits
        'start_ms': call.start_ms,
        'answer_ms': call.answer_ms,
        'end_ms': call.end_ms,
        'duration_ms': duration,
        'reason': call.reason,
        'trunk': call.trunk
    }

def summarize(calls, records, owners):
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    completed = len(records)
    active = sum(1 for c in calls if c.state != 'ENDED')
    
    answer_rate = (answered / attempts) if attempts > 0 else 0
    trunks_used = sum(1 for k in owners if k.startswith('trunk:'))
    duration_ms = sum(r['duration_ms'] for r in records)
    
    reasons = {}
    for r in records:
        reasons[r['reason']] = reasons.get(r['reason'], 0) + 1
        
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': completed,
        'answer_rate': answer_rate,
        'active': active,
        'trunks_used': trunks_used,
        'duration_ms': duration_ms,
        'reasons': reasons
    }