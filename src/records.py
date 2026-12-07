"""只对已结束呼叫写话单，计费时长从应答开始。"""


def make_record(call):
    """按README中的接口约定与验收场景实现。"""
    if call.state != 'ENDED':
        raise ValueError('only ENDED calls can produce a record')
    if call.answer_ms is None:
        duration_ms = 0
    else:
        duration_ms = call.end_ms - call.answer_ms
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': call.digits,
        'start_ms': call.start_ms,
        'answer_ms': call.answer_ms,
        'end_ms': call.end_ms,
        'duration_ms': duration_ms,
        'reason': call.reason,
        'trunk': call.trunk,
    }


def summarize(calls, records, owners):
    """按README中的接口约定与验收场景实现。"""
    calls = list(calls)
    records = list(records)
    attempts = len(calls)
    answered = sum(1 for call in calls if call.answer_ms is not None)
    completed = sum(1 for call in calls if call.state == 'ENDED')
    active = sum(1 for call in calls if call.state != 'ENDED')
    reasons = {}
    for record in records:
        reason = record.get('reason', '')
        reasons[reason] = reasons.get(reason, 0) + 1
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': completed,
        'answer_rate': answered / attempts if attempts else 0.0,
        'active': active,
        'trunks_used': sum(1 for key in owners if key.startswith('trunk:')),
        'duration_ms': sum(record.get('duration_ms', 0) for record in records),
        'reasons': reasons,
    }
