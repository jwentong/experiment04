"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):

    # ------------------------------------------------------------------
    # 查询辅助
    # ------------------------------------------------------------------
    def _active_calls(self):
        return [c for c in self.calls.values() if c.state != 'ENDED']

    def _caller_call(self, user):
        for c in self._active_calls():
            if c.caller == user:
                return c
        return None

    def _callee_call(self, user):
        for c in self._active_calls():
            if c.trunk is None and c.callee == user and c.state in ('RINGING', 'CONNECTED'):
                return c
        return None

    def _ringing_for(self, user):
        for c in self._active_calls():
            if c.state == 'RINGING' and c.trunk is None and c.callee == user:
                return c
        return None

    # ------------------------------------------------------------------
    # 业务动作
    # ------------------------------------------------------------------
    def finish(self, c, reason):
        """断开话路、释放归属、取消计时、标记 ENDED 并写一条话单；可重复调用。"""
        if c.state == 'ENDED':
            return
        c.state = 'ENDED'
        c.reason = reason
        c.end_ms = self.now
        self.cancel(c)
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.records.append(make_record(c))
        # 仍摘机的本地用户进入 waiting，挂机状态保持不动，等真实 ONHOOK
        for user in (c.caller, c.callee):
            if user in self.users and self.hooks.get(user, 0) == 1:
                self.waiting.add(user)

    def answer(self, c):
        """被叫摘机或外线应答：接通话路并记录 answer_ms。"""
        if c.state != 'RINGING':
            return
        if c.trunk is not None:
            link, slot = self.trunks[c.trunk]
            peer = Endpoint(link, slot)
        else:
            peer = self.endpoints.get(c.callee)
            if peer is None:
                self.finish(c, 'NO_ROUTE')
                return
        if not connect_pair(c.call_id, self.endpoints[c.caller], peer, self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return
        self.cancel(c)
        c.state = 'CONNECTED'
        c.answer_ms = self.now

    def dial(self, c):
        """对当前 digits 做号码分析；完整号码则占资源并进入 RINGING。"""
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'INCOMPLETE':
            return False
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return True
        if kind == 'LOCAL':
            return self._seize_local(c, result.get('target', c.digits))
        if kind == 'TRUNK':
            return self._seize_trunk(c, result.get('group'))
        self.finish(c, 'NO_ROUTE')
        return True

    def _seize_local(self, c, target):
        if self.hooks.get(target, 0) == 1 or target in self.waiting:
            self.finish(c, 'USER_BUSY')
            return True
        if not self.pool.acquire(c.call_id, ['user:' + c.caller, 'user:' + target]):
            self.finish(c, 'USER_BUSY')
            return True
        c.callee = target
        self._to_ringing(c)
        return True

    def _seize_trunk(self, c, group):
        if group != 'OUT':
            self.finish(c, 'NO_ROUTE')
            return True
        for name in self.trunks:  # T1 → T2 顺序
            if self.pool.acquire(c.call_id, ['user:' + c.caller, 'trunk:' + name]):
                c.trunk = name
                self._to_ringing(c)
                return True
        self.finish(c, 'NO_TRUNK')
        return True

    def _to_ringing(self, c):
        self.cancel(c)          # 取消收号计时，数字不再重置它
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    # ------------------------------------------------------------------
    # 事件分发
    # ------------------------------------------------------------------
    def handle(self, e):
        kind = e.get('kind')
        if kind == 'OFFHOOK':
            self._offhook(e['user'])
        elif kind == 'ONHOOK':
            self._onhook(e['user'])
        elif kind == 'DIGIT':
            self._digit(e['user'], e['value'])
        elif kind == 'ANSWER':
            self._answer_event(e.get('call_id'))
        elif kind == 'HANGUP':
            self._hangup(e.get('call_id'))
        elif kind == 'TIMEOUT':
            self._timeout(e.get('call_id'), e.get('token'), e.get('value'))

    def _offhook(self, user):
        if self.hooks.get(user, 0) == 1:
            return                          # 重复摘机，不新建呼叫
        ringing = self._ringing_for(user)
        if ringing is not None:             # 本地被叫摘机应答
            self.hooks[user] = 1
            self.waiting.discard(user)
            self.answer(ringing)
            return
        self.hooks[user] = 1
        self.waiting.discard(user)
        call_id = 'C%d' % (self.serial + 1)
        if not self.pool.acquire(call_id, ['user:' + user]):
            self.hooks[user] = 0
            return
        self.serial += 1
        c = Call(call_id=call_id, caller=user, start_ms=self.now)
        self.calls[call_id] = c
        self.arm(c, 'DIAL', DIAL_MS)

    def _onhook(self, user):
        if self.hooks.get(user, 0) == 0:
            return                          # 重复挂机
        self.hooks[user] = 0
        self.waiting.discard(user)
        c = self._caller_call(user) or self._callee_call(user)
        if c is not None:
            self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')

    def _digit(self, user, value):
        c = self._caller_call(user)
        if c is None or c.state != 'COLLECTING':
            return                          # 与当前呼叫无关的数字忽略
        c.digits += value
        self.dial(c)

    def _answer_event(self, call_id):
        c = self.calls.get(call_id)
        if c is None or c.state != 'RINGING' or c.trunk is None:
            return
        self.answer(c)

    def _hangup(self, call_id):
        c = self.calls.get(call_id)
        if c is None or c.state == 'ENDED':
            return
        self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')

    def _timeout(self, call_id, token, kind):
        c = self.calls.get(call_id)
        if c is None or c.state == 'ENDED':
            return
        if token != c.token or kind != c.timer_kind:
            return                          # 旧 token 或类型不符，状态与资源不动
        if kind == 'DIAL' and c.state == 'COLLECTING':
            self.finish(c, 'DIAL_TIMEOUT')
        elif kind == 'RING' and c.state == 'RINGING':
            self.finish(c, 'NO_ANSWER')
