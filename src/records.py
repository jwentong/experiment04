"""只对已结束呼叫写话单，计费时长从应答开始。"""

TRUNK_PREFIX = 'trunk:'


def make_record(call):
    """按README中的接口约定与验收场景实现。"""
    if call.state != 'ENDED':
        raise ValueError('只能为已结束的呼叫写话单')
    if call.answer_ms is None:
        duration = 0
    else:
        duration = call.end_ms - call.answer_ms
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': call.digits,
        'start_ms': call.start_ms,
        'answer_ms': call.answer_ms,
        'end_ms': call.end_ms,
        'duration_ms': duration,
        'reason': call.reason,
        'trunk': call.trunk,
    }


def summarize(calls, records, owners):
    """按README中的接口约定与验收场景实现。"""
    attempts = len(calls)
    answered = sum(1 for call in calls if call.answer_ms is not None)
    active = sum(1 for call in calls if call.state != 'ENDED')
    trunks_used = sum(1 for key in owners if key.startswith(TRUNK_PREFIX))

    reasons = {}
    for record in records:
        reasons[record['reason']] = reasons.get(record['reason'], 0) + 1

    return {
        'attempts': attempts,
        'answered': answered,
        'completed': len(records),
        'answer_rate': (answered / attempts) if attempts else 0.0,
        'active': active,
        'trunks_used': trunks_used,
        'duration_ms': sum(record['duration_ms'] for record in records),
        'reasons': reasons,
    }
