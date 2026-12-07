"""只对已结束呼叫写话单，计费时长从应答开始。"""


def make_record(call):
    """为已结束的呼叫生成话单；未结束呼叫抛 ValueError。"""
    if call.state != 'ENDED':
        raise ValueError('只有已结束的呼叫才能生成话单')
    answered = call.answer_ms is not None
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': call.digits,
        'start_ms': call.start_ms,
        'answer_ms': call.answer_ms,
        'end_ms': call.end_ms,
        'duration_ms': (call.end_ms - call.answer_ms) if answered else 0,
        'reason': call.reason,
        'trunk': call.trunk,
    }


def summarize(calls, records, owners):
    """汇总尝试数、接通数、活跃数、中继占用、计费总时长与结束原因。"""
    calls = list(calls)
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    active = sum(1 for c in calls if c.state != 'ENDED')
    completed = sum(1 for c in calls if c.state == 'ENDED')
    reasons = {}
    for c in calls:
        if c.state == 'ENDED':
            reasons[c.reason] = reasons.get(c.reason, 0) + 1
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': completed,
        'answer_rate': (answered / attempts) if attempts else 0.0,
        'active': active,
        'trunks_used': sum(1 for key in owners if str(key).startswith('trunk:')),
        'duration_ms': sum(r['duration_ms'] for r in records),
        'reasons': reasons,
    }
