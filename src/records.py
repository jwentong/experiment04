"""只对已结束呼叫写话单，计费时长从应答开始。"""


def make_record(call):
    """把已结束的 Call 转成一条话单；未应答时 answer_ms 为 None、时长为 0。"""
    if call.state != 'ENDED':
        raise ValueError('只有已结束的呼叫才能写话单')
    answered = call.answer_ms is not None
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': call.digits,
        'start_ms': call.start_ms,
        'answer_ms': call.answer_ms if answered else None,
        'end_ms': call.end_ms,
        'duration_ms': int(call.end_ms - call.answer_ms) if answered else 0,
        'reason': call.reason,
        'trunk': call.trunk,
    }


def summarize(calls, records, owners):
    """运行统计：接通率分母为全部呼叫尝试，零尝试时为 0。"""
    calls = list(calls)
    records = list(records)
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)

    duration_ms = 0
    reasons = {}
    for record in records:
        duration_ms += int(record.get('duration_ms') or 0)
        key = record.get('reason') or ''
        reasons[key] = reasons.get(key, 0) + 1

    return {
        'attempts': attempts,
        'answered': answered,
        'completed': sum(1 for c in calls if c.state == 'ENDED'),
        'answer_rate': (answered / attempts) if attempts else 0.0,
        'active': sum(1 for c in calls if c.state != 'ENDED'),
        'trunks_used': len({k for k in owners if str(k).startswith('trunk:')}),
        'duration_ms': duration_ms,
        'reasons': reasons,
    }
