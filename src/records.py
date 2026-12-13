"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """把已结束呼叫转成话单字典；未结束呼叫抛 ValueError。

    callee 记录拨打的 digits；未应答时 answer_ms 为 None、duration_ms 为 0。
    """
    if getattr(call, 'state', None) != 'ENDED':
        raise ValueError('make_record 只接受 ENDED 呼叫')
    answer_ms = call.answer_ms
    duration_ms = (call.end_ms - answer_ms) if answer_ms is not None else 0
    callee = call.callee if call.callee is not None else call.digits
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': callee,
        'start_ms': call.start_ms,
        'answer_ms': answer_ms,
        'end_ms': call.end_ms,
        'duration_ms': duration_ms,
        'reason': call.reason,
        'trunk': call.trunk,
    }

def summarize(calls, records, owners):
    """运行统计：attempts、answered、completed、answer_rate、active、trunks_used、duration_ms、reasons。

    接通率分母为全部呼叫尝试；零尝试时 answer_rate 为 0。
    """
    attempts = len(calls)
    answered = sum(1 for c in calls if c.answer_ms is not None)
    completed = len(records)
    answer_rate = (answered / attempts) if attempts else 0.0
    active = attempts - completed
    trunks_used = sum(1 for key in owners if key.startswith('trunk:'))
    duration_ms = sum(r['duration_ms'] for r in records)
    reasons = {}
    for r in records:
        reasons[r['reason']] = reasons.get(r['reason'], 0) + 1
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
