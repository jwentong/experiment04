"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """把一个已结束 Call 转换为固定字段的话单。"""
    if call.state != 'ENDED':
        raise ValueError('只有已结束呼叫才能生成话单')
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
    """汇总尝试、应答、完成、资源占用和话单时长。"""
    answered = sum(call.answer_ms is not None for call in calls)
    active = sum(call.state != 'ENDED' for call in calls)
    reasons = {}
    for call in calls:
        if call.state == 'ENDED' and call.reason:
            reasons[call.reason] = reasons.get(call.reason, 0) + 1
    return {
        'attempts': len(calls),
        'answered': answered,
        'completed': len(records),
        'answer_rate': (answered / len(calls)) if calls else 0.0,
        'active': active,
        'trunks_used': len({call_id for key, call_id in owners.items()
                            if key.startswith('trunk:')}),
        'duration_ms': sum(record['duration_ms'] for record in records),
        'reasons': reasons,
    }
