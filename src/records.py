"""只对已结束呼叫写话单，计费时长从应答开始。"""
from collections import Counter

def make_record(call):
    """0ms应答仍为有效应答，未应答呼叫时长为零。"""
    if call.state != 'ENDED':
        raise ValueError('只能为已结束呼叫生成话单')
    return {
        'call_id': call.call_id, 'caller': call.caller, 'callee': call.digits,
        'start_ms': call.start_ms, 'answer_ms': call.answer_ms, 'end_ms': call.end_ms,
        'duration_ms': 0 if call.answer_ms is None else call.end_ms - call.answer_ms,
        'reason': call.reason, 'trunk': call.trunk,
    }

def summarize(calls, records, owners):
    """应答数含活动呼叫，时长和结束原因仅统计已结束话单。"""
    calls = list(calls)
    records = list(records)
    attempts = len(calls)
    answered = sum(c.answer_ms is not None for c in calls)
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': len(records),
        'answer_rate': answered / attempts if attempts else 0.0,
        'active': sum(c.state != 'ENDED' for c in calls),
        'trunks_used': sum(key.startswith('trunk:') for key in owners),
        'duration_ms': sum(r['duration_ms'] for r in records),
        'reasons': dict(Counter(r['reason'] for r in records)),
    }
