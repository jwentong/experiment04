"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """按README中的接口约定与验收场景实现。"""
    if call.state != 'ENDED':
        raise ValueError('只有已结束呼叫可以生成话单')
    duration = 0 if call.answer_ms is None else call.end_ms - call.answer_ms
    return dict(call_id=call.call_id, caller=call.caller, callee=call.digits,
                start_ms=call.start_ms, answer_ms=call.answer_ms, end_ms=call.end_ms,
                duration_ms=duration, reason=call.reason, trunk=call.trunk)

def summarize(calls, records, owners):
    """按README中的接口约定与验收场景实现。"""
    calls = list(calls)
    records = list(records)
    attempts = len(calls)
    answered = sum(c.answer_ms is not None for c in calls)
    reasons = {}
    for row in records:
        reasons[row['reason']] = reasons.get(row['reason'], 0) + 1
    return dict(attempts=attempts, answered=answered, completed=len(records),
                answer_rate=answered / attempts if attempts else 0.0,
                active=sum(c.state != 'ENDED' for c in calls),
                trunks_used=sum(k.startswith('trunk:') for k in owners),
                duration_ms=sum(r['duration_ms'] for r in records), reasons=reasons)
