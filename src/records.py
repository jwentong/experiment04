"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """未应答时answer_ms为null、duration为0；应答时长=end_ms-answer_ms。"""
    if call.state != 'ENDED':
        raise ValueError('只能为已结束的呼叫生成话单')
    answered = call.answer_ms is not None
    return {'call_id': call.call_id, 'caller': call.caller, 'callee': call.digits,
            'start_ms': call.start_ms, 'answer_ms': call.answer_ms, 'end_ms': call.end_ms,
            'duration_ms': call.end_ms - call.answer_ms if answered else 0,
            'reason': call.reason, 'trunk': call.trunk}

def summarize(calls, records, owners):
    """接通率分母为全部尝试；trunks_used只数被占用的中继键。"""
    calls = list(calls)
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    reasons = {}
    for c in calls:
        if c.state == 'ENDED':
            reasons[c.reason] = reasons.get(c.reason, 0) + 1
    return {'attempts': attempts, 'answered': answered,
            'completed': sum(1 for c in calls if c.state == 'ENDED'),
            'answer_rate': answered / attempts if attempts else 0.0,
            'active': sum(1 for c in calls if c.state != 'ENDED'),
            'trunks_used': len({k for k in owners if k.startswith('trunk:')}),
            'duration_ms': sum(r['duration_ms'] for r in records), 'reasons': reasons}
