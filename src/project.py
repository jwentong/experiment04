"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

# 本模型只配置 OUT 中继组；其他组在号码分析完成后以 NO_ROUTE 结束。
TRUNK_GROUP='OUT'

class Project(Kernel):
    """在 Kernel 的事件框架上实现 8 分机 2 中继的接续业务。"""

    # ---- 资源键与端点 ----
    @staticmethod
    def user_key(user):
        return f'user:{user}'

    @staticmethod
    def trunk_key(trunk):
        return f'trunk:{trunk}'

    def trunk_endpoint(self,trunk):
        link,slot=self.trunks[trunk]
        return Endpoint(link,slot)

    # ---- 查询辅助 ----
    def calls_of(self,user):
        """该用户仍参与（未结束）的呼叫；只有本地呼叫才比较 callee 分机号。"""
        return [c for c in self.calls.values()
                if c.state!='ENDED' and (c.caller==user or (c.trunk is None and c.callee==user))]

    def collecting_of(self,user):
        for c in self.calls.values():
            if c.state=='COLLECTING' and c.caller==user:return c
        return None

    def ringing_to(self,user):
        for c in self.calls.values():
            if c.state=='RINGING' and c.trunk is None and c.callee==user:return c
        return None

    def free_trunk(self):
        for trunk in self.trunks:
            if self.pool.owners.get(self.trunk_key(trunk)) is None:return trunk
        return None

    # ---- 结束与应答 ----
    def finish(self,c,reason):
        """可重复调用：第一次拆话路、释放归属、停计时、写话单，之后不再修改。"""
        if c.state=='ENDED':return False
        disconnect_pair(c.call_id,self.tables)
        self.cancel(c)
        self.pool.release(c.call_id)
        c.state='ENDED';c.end_ms=self.now;c.reason=reason
        self.records.append(make_record(c))
        # 只把“仍真实摘机”的本方用户放入 waiting，绝不强行改写 hooks。
        parties=[c.caller]
        if c.trunk is None and c.callee in self.users:parties.append(c.callee)
        for user in parties:
            if self.hooks.get(user)==1:self.waiting.add(user)
        return True

    def answer(self,c):
        """接通话路；交换网络拒绝时以 NETWORK_BUSY 结束并清理全部归属。"""
        a=self.endpoints[c.caller]
        b=self.trunk_endpoint(c.trunk) if c.trunk else self.endpoints[c.callee]
        if not connect_pair(c.call_id,a,b,self.tables):
            self.finish(c,'NETWORK_BUSY');return False
        c.state='CONNECTED';c.answer_ms=self.now
        self.cancel(c)
        return True

    def reserve(self,c,key):
        return self.pool.acquire(c.call_id,[key])

    def dial(self,c):
        """对当前 digits 做号码分析：不完整继续收号，完整后占用被叫或首个可用中继。"""
        route=resolve(c.digits,c.caller,self.users,self.routes)
        kind=route['kind']
        if kind=='INCOMPLETE':return True          # 数字输入不重置 DIAL 时限
        if kind in ('INVALID','SELF_CALL'):
            self.finish(c,kind);return False
        if kind=='LOCAL':
            target=route['target']
            if self.hooks.get(target)==1 or target in self.waiting or not self.reserve(c,self.user_key(target)):
                self.finish(c,'USER_BUSY');return False
            c.callee=target
        else:                                       # TRUNK
            if route.get('group')!=TRUNK_GROUP or not self.trunks:
                self.finish(c,'NO_ROUTE');return False
            trunk=self.free_trunk()
            if trunk is None or not self.reserve(c,self.trunk_key(trunk)):
                self.finish(c,'NO_TRUNK');return False
            c.trunk=trunk                         # 外线是模拟端点，不填写本地 callee
        self.cancel(c)                              # 停止收号计时
        c.state='RINGING'
        self.arm(c,'RING',RING_MS)
        return True

    # ---- 事件处理 ----
    def handle(self,e):
        kind=e.get('kind')
        if kind=='OFFHOOK':return self.offhook(e['user'])
        if kind=='ONHOOK':return self.onhook(e['user'])
        if kind=='DIGIT':return self.digit(e['user'],e['value'])
        if kind=='ANSWER':return self.external_answer(e.get('call_id'))
        if kind=='HANGUP':return self.external_hangup(e.get('call_id'))
        if kind=='TIMEOUT':return self.timeout(e.get('call_id'),e.get('value'),e.get('token'))
        raise ValueError(f'未知事件类型 {kind}')

    def offhook(self,user):
        if self.hooks.get(user)==1:return False    # 重复摘机采样：不重复建呼叫
        self.hooks[user]=1
        self.waiting.discard(user)
        ringing=self.ringing_to(user)
        if ringing is not None:return self.answer(ringing)   # 本地被叫摘机即应答
        if self.calls_of(user) or self.pool.owners.get(self.user_key(user)) is not None:
            return False
        call_id=f'C{self.serial+1}'
        if not self.pool.acquire(call_id,[self.user_key(user)]):
            self.hooks[user]=0
            return False
        self.serial+=1
        c=Call(call_id=call_id,caller=user,start_ms=self.now)
        self.calls[call_id]=c
        self.arm(c,'DIAL',DIAL_MS)                 # 从摘机起算的 5000ms 总收号时限
        return True

    def onhook(self,user):
        if self.hooks.get(user)==0:return False    # 重复挂机采样
        self.hooks[user]=0
        if user in self.waiting:
            self.waiting.discard(user)
            return True                            # 真实挂机后结束等待，可再次摘机
        for c in list(self.calls_of(user)):
            self.finish(c,'NORMAL_CLEAR' if c.state=='CONNECTED' else 'CALLER_CANCEL')
        return True

    def digit(self,user,value):
        c=self.collecting_of(user)
        if c is None:return False                  # 与收号中的呼叫无关的数字忽略
        c.digits+=value
        return self.dial(c)

    def external_answer(self,call_id):
        c=self.calls.get(call_id)
        if c is None or c.trunk is None or c.state!='RINGING':return False
        return self.answer(c)

    def external_hangup(self,call_id):
        c=self.calls.get(call_id)
        if c is None or c.trunk is None or c.state not in ('RINGING','CONNECTED'):return False
        return self.finish(c,'NORMAL_CLEAR' if c.state=='CONNECTED' else 'CALLER_CANCEL')

    def timeout(self,call_id,kind,token):
        c=self.calls.get(call_id)
        if c is None or c.state=='ENDED':return False
        if token!=c.token or c.timer_kind!=kind:return False   # 旧 token 或类型不符：保持状态与资源
        if kind=='DIAL' and c.state=='COLLECTING':return self.finish(c,'DIAL_TIMEOUT')
        if kind=='RING' and c.state=='RINGING':return self.finish(c,'NO_ANSWER')
        return False
