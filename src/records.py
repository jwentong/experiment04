"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """把已结束呼叫转换为一条话单；未应答时 answer_ms 为 null、duration_ms 为 0。"""
    if call.state != 'ENDED':
        raise ValueError('只有已结束的呼叫才能生成话单')
    end_ms = call.end_ms
    answer_ms = call.answer_ms
    duration = 0 if answer_ms is None else (end_ms or 0) - answer_ms
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': call.digits or call.callee,
        'start_ms': call.start_ms,
        'answer_ms': answer_ms,
        'end_ms': end_ms,
        'duration_ms': duration,
        'reason': call.reason,
        'trunk': call.trunk,
    }


def summarize(calls, records, owners):
    """统计呼叫尝试、接通、结束、占用与话单总时长。"""
    calls = list(calls)
    records = list(records)
    attempts = len(calls)
    answered = sum(1 for call in calls if call.answer_ms is not None)
    active = sum(1 for call in calls if call.state != 'ENDED')
    reasons = {}
    for record in records:
        reasons[record['reason']] = reasons.get(record['reason'], 0) + 1
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': len(records),
        'answer_rate': (answered / attempts) if attempts else 0.0,
        'active': active,
        'trunks_used': sum(1 for key in owners if key.startswith('trunk:')),
        'duration_ms': sum(record['duration_ms'] for record in records),
        'reasons': reasons,
    }
