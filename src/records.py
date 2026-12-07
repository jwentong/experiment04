"""只对已结束呼叫写话单，计费时长从应答开始。"""
from collections import Counter


def make_record(call):
    """仅接受ENDED呼叫；未应答时answer_ms为None、duration_ms为0。"""
    if call.state != 'ENDED':
        raise ValueError('只有已结束的呼叫才能生成话单')
    answered = call.answer_ms
    duration = 0 if answered is None else int(call.end_ms) - int(answered)
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': call.digits,
        'start_ms': call.start_ms,
        'answer_ms': answered,
        'end_ms': call.end_ms,
        'duration_ms': duration,
        'reason': call.reason,
        'trunk': call.trunk,
    }


def summarize(calls, records, owners):
    """统计尝试、接通、完成、接通率、中继占用、总时长与结束原因。"""
    calls = list(calls)
    records = list(records)
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    completed = sum(1 for c in calls if c.state == 'ENDED')
    active = sum(1 for c in calls if c.state != 'ENDED')
    reasons = Counter(c.reason for c in calls if c.state == 'ENDED')
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': completed,
        'answer_rate': (answered / attempts) if attempts else 0.0,
        'active': active,
        'trunks_used': sum(1 for key in owners if str(key).startswith('trunk:')),
        'duration_ms': sum(int(row['duration_ms']) for row in records),
        'reasons': dict(reasons),
    }
