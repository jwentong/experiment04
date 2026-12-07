"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """把 ENDED 呼叫转成话单。未应答时 answer_ms 为空且时长为 0。"""
    if call.state != 'ENDED':
        raise ValueError('只能为已结束呼叫生成话单')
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
    """统计全部尝试、接通、结束、活跃、中继占用与话单时长。"""
    calls = list(calls)
    records = list(records)
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    completed = sum(1 for c in calls if c.state == 'ENDED')
    active = attempts - completed
    answer_rate = answered / attempts if attempts else 0.0
    trunks_used = sum(1 for key in owners if str(key).startswith('trunk:'))
    duration_ms = sum(int(r.get('duration_ms', 0)) for r in records)
    reasons = {}
    for record in records:
        reason = record.get('reason', '')
        reasons[reason] = reasons.get(reason, 0) + 1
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
