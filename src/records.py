"""只对已结束呼叫写话单，计费时长从应答开始。"""

def make_record(call):
    """按README中的接口约定与验收场景实现。"""
    if getattr(call, 'state', '') != 'ENDED':
        raise ValueError("只能为已结束(ENDED)的呼叫生成话单")
        
    ans = getattr(call, 'answer_ms', None)
    end = getattr(call, 'end_ms', None)
    # 未应答时 duration=0，应答时长 = end - answer
    dur = (end - ans) if (ans is not None and end is not None) else 0
    
    return {
        'call_id': call.call_id,
        'caller': call.caller,
        'callee': call.digits,  # 话单中的 callee 记录的是拨打的号码
        'start_ms': getattr(call, 'start_ms', 0),
        'answer_ms': ans,
        'end_ms': end,
        'duration_ms': dur,
        'reason': getattr(call, 'reason', ''),
        'trunk': getattr(call, 'trunk', None)
    }

def summarize(calls, records, owners):
    """按README中的接口约定与验收场景实现。"""
    attempts = len(calls)
    answered = 0
    completed = len(records)
    
    # 遍历当前所有呼叫，统计已应答数量
    for c in calls:
        if getattr(c, 'answer_ms', None) is not None:
            answered += 1
            
    active = attempts - completed
    
    duration_ms = sum(r.get('duration_ms', 0) for r in records)
    
    # 统计使用过的中继（结合话单和当前资源占用）
    trunks_used_set = set()
    for r in records:
        if r.get('trunk'):
            trunks_used_set.add(r['trunk'])
    for k in owners:
        if k.startswith('trunk:'):
            trunks_used_set.add(k.split(':')[1])
            
    # 统计结束原因
    reasons = {}
    for r in records:
        rea = r.get('reason')
        if rea:
            reasons[rea] = reasons.get(rea, 0) + 1
            
    return {
        'attempts': attempts,
        'answered': answered,
        'completed': completed,
        'answer_rate': answered / attempts if attempts > 0 else 0.0,
        'active': active,
        'trunks_used': len(trunks_used_set),
        'duration_ms': duration_ms,
        'reasons': reasons
    }