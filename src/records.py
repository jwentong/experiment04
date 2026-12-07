"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """按README中的接口约定与验收场景实现。"""
    if call.state != 'ENDED':
        raise ValueError('只能为已结束呼叫生成话单')
    end_ms = call.end_ms if call.end_ms is not None else 0
    duration_ms = (
        end_ms - call.answer_ms
        if call.answer_ms is not None
        else 0
    )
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
    finished = [call for call in calls if call.state == 'ENDED']
    reasons = {}
    for call in finished:
        if call.reason:
            reasons[call.reason] = reasons.get(call.reason, 0) + 1

    attempts = len(calls)
    answered = sum(call.answer_ms is not None for call in calls)
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': len(finished),
        'answer_rate': answered / attempts if attempts else 0.0,
        'active': sum(call.state != 'ENDED' for call in calls),
        'trunks_used': sum(
            isinstance(key, str) and key.startswith('trunk:')
            for key in owners
        ),
        'duration_ms': sum(record['duration_ms'] for record in records),
        'reasons': reasons,
    }
