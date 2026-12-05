"""流程验证用部分实现，仅识别空前缀和自呼，其余仍待完成。"""
def resolve(digits,caller,users,routes):
    if digits=='':return {'kind':'INCOMPLETE'}
    if digits==caller:return {'kind':'SELF_CALL','target':digits}
    raise NotImplementedError('流程测试尚未实现完整号码路由')
