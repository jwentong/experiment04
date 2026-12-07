"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """按README中的接口约定与验收场景实现。"""
    if call.state!='ENDED':
        raise ValueError('只有已结束的呼叫才能生成话单')
    answered=call.answer_ms is not None
    duration=0 if not answered or call.end_ms is None else call.end_ms-call.answer_ms
    return {'call_id':call.call_id,'caller':call.caller,'callee':call.digits,
            'start_ms':call.start_ms,'answer_ms':call.answer_ms,'end_ms':call.end_ms,
            'duration_ms':duration,'reason':call.reason,'trunk':call.trunk}

def summarize(calls, records, owners):
    """按README中的接口约定与验收场景实现。"""
    attempts=len(calls)
    answered=sum(1 for c in calls if c.answer_ms is not None)
    completed=len(records)
    active=sum(1 for c in calls if c.state!='ENDED')
    trunks_used=sum(1 for key in owners if key.startswith('trunk:'))
    duration_ms=sum(int(r.get('duration_ms',0)) for r in records)
    reasons={}
    for r in records:
        reason=r.get('reason','')
        reasons[reason]=reasons.get(reason,0)+1
    return {'attempts':attempts,'answered':answered,'completed':completed,
            'answer_rate':(answered/attempts if attempts else 0.0),
            'active':active,'trunks_used':trunks_used,'duration_ms':duration_ms,
            'reasons':reasons}
