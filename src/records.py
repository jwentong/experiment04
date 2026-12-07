"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """仅接受 ENDED 呼叫；未应答时 answer_ms 为 None 且时长记 0。"""
    if call.state!='ENDED':raise ValueError('只有已结束的呼叫才能生成话单')
    answered=call.answer_ms is not None
    duration=call.end_ms-call.answer_ms if answered else 0
    return {'call_id':call.call_id,'caller':call.caller,'callee':call.digits,
            'start_ms':call.start_ms,'answer_ms':call.answer_ms,'end_ms':call.end_ms,
            'duration_ms':duration,'reason':call.reason,'trunk':call.trunk}

def summarize(calls,records,owners):
    """接通率分母为全部呼叫尝试；trunks_used 只统计仍被占用的中继资源。"""
    calls=list(calls);records=list(records);owners=dict(owners or {})
    attempts=len(calls)
    answered=sum(1 for call in calls if call.answer_ms is not None)
    reasons={}
    for record in records:
        reasons[record['reason']]=reasons.get(record['reason'],0)+1
    return {'attempts':attempts,'answered':answered,'completed':len(records),
            'answer_rate':answered/attempts if attempts else 0.0,
            'active':sum(1 for call in calls if call.state!='ENDED'),
            'trunks_used':sum(1 for key in owners if key.startswith('trunk:')),
            'duration_ms':sum(record['duration_ms'] for record in records),
            'reasons':reasons}
