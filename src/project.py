"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):
    """8 分机、2 中继的教学交换机整机业务。"""

    # ---------------- 事件入口 ----------------
    def handle(self, e):
        kind = e['kind']
        if kind == 'OFFHOOK':
            self._offhook(e['user'])
        elif kind == 'ONHOOK':
            self._onhook(e['user'])
        elif kind == 'DIGIT':
            self._digit(e['user'], e['value'])
        elif kind == 'ANSWER':
            call = self.calls.get(e['call_id'])
            if call is not None and call.trunk is not None:
                self.answer(call)
        elif kind == 'HANGUP':
            call = self.calls.get(e['call_id'])
            if call is not None and call.trunk is not None and call.state != 'ENDED':
                self.finish(call, 'NORMAL_CLEAR' if call.state == 'CONNECTED' else 'CALLER_CANCEL')
        elif kind == 'TIMEOUT':
            self._timeout(e)

    # ---------------- 内部事件处理 ----------------
    def _offhook(self, user):
        if self.hooks[user] == 1:
            return  # 重复摘机，不重复创建呼叫
        self.hooks[user] = 1
        # 若该用户是某通振铃呼叫的被叫，则视为应答。
        for call in self.calls.values():
            if call.state == 'RINGING' and call.trunk is None and call.callee == user:
                self.answer(call)
                return
        # 否则建立新呼叫：预留主叫资源、开始收号并 arm DIAL。
        self.serial += 1
        call_id = f'C{self.serial}'
        call = Call(call_id=call_id, caller=user, start_ms=self.now)
        self.calls[call_id] = call
        self.pool.acquire(call_id, [f'user:{user}'])
        self.arm(call, 'DIAL', DIAL_MS)

    def _onhook(self, user):
        self.hooks[user] = 0
        if user in self.waiting:
            self.waiting.discard(user)
            return
        for call in self.calls.values():
            if call.state != 'ENDED' and (call.caller == user or call.callee == user):
                self.finish(call, 'NORMAL_CLEAR' if call.state == 'CONNECTED' else 'CALLER_CANCEL')
                return

    def _digit(self, user, digit):
        call = None
        for c in self.calls.values():
            if c.caller == user and c.state == 'COLLECTING':
                call = c
                break
        if call is None:
            return  # 无关用户数字忽略
        call.digits += digit
        result = resolve(call.digits, call.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'INCOMPLETE':
            return
        if kind == 'INVALID':
            self.finish(call, 'INVALID')
        elif kind == 'SELF_CALL':
            self.finish(call, 'SELF_CALL')
        elif kind in ('LOCAL', 'TRUNK'):
            self.dial(call)

    def _timeout(self, e):
        call = self.calls.get(e['call_id'])
        if call is None or call.state == 'ENDED':
            return
        if e.get('token') != call.token:
            return  # 旧定时器，状态与资源不变
        if e.get('value') == 'DIAL' and call.state == 'COLLECTING':
            self.finish(call, 'DIAL_TIMEOUT')
        elif e.get('value') == 'RING' and call.state == 'RINGING':
            self.finish(call, 'NO_ANSWER')

    # ---------------- 业务方法 ----------------
    def dial(self, c):
        """号码分析后申请被叫或中继，进入 RINGING 并 arm RING。"""
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'LOCAL':
            target = result['target']
            c.callee = target
            if self.hooks[target] != 0 or target in self.waiting or \
                    not self.pool.acquire(c.call_id, [f'user:{target}']):
                self.finish(c, 'USER_BUSY')
                return
        elif kind == 'TRUNK':
            c.callee = result['target']
            if result.get('group') != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
            for name in self.trunks:
                if self.pool.acquire(c.call_id, [f'trunk:{name}']):
                    c.trunk = name
                    break
            else:
                self.finish(c, 'NO_TRUNK')
                return
        else:
            return
        self.cancel(c)                 # 取消收号计时
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)   # 开始振铃计时

    def answer(self, c):
        """本地被叫摘机或外线 ANSWER：接通成功则 CONNECTED，失败则 NETWORK_BUSY。"""
        if c.state != 'RINGING':
            return
        a = self.endpoints[c.caller]
        if c.trunk is None:
            b = self.endpoints[c.callee]
        else:
            link, slot = self.trunks[c.trunk]
            b = Endpoint(link, slot)
        if connect_pair(c.call_id, a, b, self.tables):
            c.state = 'CONNECTED'
            c.answer_ms = self.now
            self.cancel(c)
        else:
            self.finish(c, 'NETWORK_BUSY')

    def finish(self, c, reason):
        """断开话路、释放归属、取消计时、写一条话单；重复调用不再修改。"""
        if c.state == 'ENDED':
            return
        # 仍摘机的本地参与方（本呼叫拥有其资源）进入 waiting，等待真实 ONHOOK。
        for key, owner in list(self.pool.owners.items()):
            if owner == c.call_id and key.startswith('user:'):
                user = key[len('user:'):]
                if self.hooks.get(user) == 1:
                    self.waiting.add(user)
        c.end_ms = self.now
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = 'ENDED'
        c.reason = reason
        self.records.append(make_record(c))
