"""话单与运行统计：话单只来自已结束呼叫，计费时长从应答时刻起算。"""


def make_record(call):
    """把 ENDED 呼叫转成一条话单；未应答时 answer_ms 为 None、duration_ms 为 0。"""
    if call.state != 'ENDED':
        raise ValueError('只能为已结束的呼叫生成话单')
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
    """统计尝试数、接通数、结束数、接通率、活动呼叫、占用中继、计费总时长与结束原因。"""
    calls = list(calls)
    records = list(records)
    owners = dict(owners)
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    active_ids = {c.call_id for c in calls if c.state != 'ENDED'}
    reasons = {}
    for r in records:
        key = r['reason']
        reasons[key] = reasons.get(key, 0) + 1
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': len(records),
        'answer_rate': answered / attempts if attempts else 0.0,
        'active': len(active_ids),
        'trunks_used': sum(1 for k, v in owners.items() if str(k).startswith('trunk:') and v in active_ids),
        'duration_ms': sum(r['duration_ms'] for r in records),
        'reasons': reasons,
    }
