def detect_hook_events(previous,current):
    if previous.keys()!=current.keys():raise ValueError('采样用户集合不一致')
    result=[]
    for n in sorted(current):
        if previous[n] not in (0,1) or current[n] not in (0,1):raise ValueError('摘挂机值必须为0或1')
        if previous[n]!=current[n]:result.append({'user':n,'kind':'OFFHOOK' if current[n] else 'ONHOOK'})
    return result
