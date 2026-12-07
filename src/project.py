"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        """按README中的接口约定与验收场景实现。"""
        if c.state=='ENDED':
            return  # 可重复调用：第一次结束后不再改状态、资源与话单
        disconnect_pair(c.call_id,self.tables)
        self.cancel(c)
        c.state='ENDED'
        c.reason=reason
        c.end_ms=self.now
        self.pool.release(c.call_id)
        # 仍摘机的本地用户进入等待挂机，只有真实ONHOOK后才恢复空闲
        for user in (c.caller,c.callee):
            if user in self.hooks and self.hooks[user]==1:
                self.waiting.add(user)
        self.records.append(make_record(c))

    def answer(self, c):
        """按README中的接口约定与验收场景实现。"""
        if c.state!='RINGING':
            return
        if c.trunk is not None:
            other=Endpoint(*self.trunks[c.trunk])
        elif c.callee is not None:
            other=self.endpoints[c.callee]
        else:
            return
        # 先尝试建立双向真实话路；成功后取消振铃定时器并记录应答时刻
        if connect_pair(c.call_id,self.endpoints[c.caller],other,self.tables):
            self.cancel(c)
            c.state='CONNECTED'
            c.answer_ms=self.now
        else:
            self.finish(c,'NETWORK_BUSY')

    def dial(self, c):
        """按README中的接口约定与验收场景实现。"""
        result=resolve(c.digits,c.caller,self.users,self.routes)
        kind=result['kind']
        if kind=='INCOMPLETE':
            return  # 继续收号
        if kind not in ('LOCAL','TRUNK'):
            self.finish(c,kind)  # INVALID / SELF_CALL
            return
        if kind=='LOCAL':
            target=result['target']
            if self.hooks.get(target) or target in self.waiting:
                self.finish(c,'USER_BUSY')
                return
            if not self.pool.acquire(c.call_id,['user:'+c.caller,'user:'+target]):
                self.finish(c,'USER_BUSY')
                return
            c.callee=target
            self.cancel(c)
            c.state='RINGING'
            self.arm(c,'RING',RING_MS)
            return
        group=result['group']
        if group!='OUT':
            self.finish(c,'NO_ROUTE')
            return
        # 出局按T1、T2顺序选择首个空闲中继，振铃阶段即占用
        for trunk in self.trunks:
            if self.pool.acquire(c.call_id,['trunk:'+trunk]):
                c.trunk=trunk
                self.cancel(c)
                c.state='RINGING'
                self.arm(c,'RING',RING_MS)
                return
        self.finish(c,'NO_TRUNK')

    def handle(self, e):
        """按README中的接口约定与验收场景实现。"""
        kind=e['kind']
        if kind in ('OFFHOOK','ONHOOK'):
            self._hook(e)
        elif kind=='DIGIT':
            self._digit(e)
        elif kind in ('ANSWER','HANGUP'):
            self._external(e)
        elif kind=='TIMEOUT':
            self._timeout(e)

    def _active_call_of(self,user,state=None):
        for c in reversed(list(self.calls.values())):
            if c.state=='ENDED':
                continue
            if state is not None and c.state!=state:
                continue
            if c.caller==user or c.callee==user:
                return c
        return None

    def _hook(self,e):
        user=e['user']
        if e['kind']=='OFFHOOK':
            if self.hooks[user]:
                return  # 重复摘机采样不产生新呼叫
            self.hooks[user]=1
            if user in self.waiting:
                self.waiting.discard(user)
                return
            ringing=self._active_call_of(user,'RINGING')
            if ringing is not None and ringing.callee==user:
                self.answer(ringing)
                return
            self.serial+=1
            cid='C'+str(self.serial)
            c=Call(cid,user,self.now)
            self.calls[cid]=c
            self.pool.acquire(cid,['user:'+user])
            self.arm(c,'DIAL',DIAL_MS)
            return
        if not self.hooks[user]:
            return  # 重复挂机采样直接忽略
        self.hooks[user]=0
        if user in self.waiting:
            self.waiting.discard(user)
            return
        c=self._active_call_of(user)
        if c is None:
            return
        reason='NORMAL_CLEAR' if c.state=='CONNECTED' else 'CALLER_CANCEL'
        self.finish(c,reason)

    def _digit(self,e):
        c=next((x for x in reversed(list(self.calls.values()))
                if x.state=='COLLECTING' and x.caller==e['user']),None)
        if c is None:
            return  # 无关用户的数字忽略
        c.digits+=e['value']
        self.dial(c)

    def _external(self,e):
        c=self.calls.get(e.get('call_id'))
        if c is None or c.state=='ENDED' or c.trunk is None:
            return  # ANSWER/HANGUP仅对已建立的中继呼叫生效
        if e['kind']=='ANSWER':
            if c.state=='RINGING':
                self.answer(c)
            return
        self.finish(c,'NORMAL_CLEAR' if c.state=='CONNECTED' else 'CALLER_CANCEL')

    def _timeout(self,e):
        c=self.calls.get(e.get('call_id'))
        if c is None or c.state=='ENDED':
            return
        # 旧token或类型不符的超时保持状态、话路和资源不变
        if e.get('token')!=c.token or e.get('value')!=c.timer_kind:
            return
        if e['value']=='DIAL' and c.state=='COLLECTING':
            self.finish(c,'DIAL_TIMEOUT')
        elif e['value']=='RING' and c.state=='RINGING':
            self.finish(c,'NO_ANSWER')