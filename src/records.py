"""只对已结束呼叫写话单，计费时长从应答开始。"""


def make_record(call):
    """将 ENDED 的 Call 转为话单字典；非 ENDED 抛 ValueError。"""
    if call.state != 'ENDED':
        raise ValueError('only ENDED calls can be recorded')
    duration = 0 if call.answer_ms is None else call.end_ms - call.answer_ms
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
    """运行统计：attempts/answered/completed/answer_rate/active/trunks_used/duration_ms/reasons。"""
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    completed = sum(1 for c in calls if c.state == 'ENDED')
    answer_rate = answered / attempts if attempts else 0.0
    active = sum(1 for c in calls if c.state != 'ENDED')
    trunks_used = sum(1 for k in owners if k.startswith('trunk:'))
    duration_ms = sum(r['duration_ms'] for r in records)
    reasons = {}
    for c in calls:
        reasons[c.reason] = reasons.get(c.reason, 0) + 1
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': completed,
        'answer_rate': answer_rate,
        'active': active,
        'trunks_used': trunks_used,
        'duration_ms': duration_ms,
        'reasons': reasons,
    }
