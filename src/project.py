"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

ACTIVE = ('COLLECTING', 'RINGING', 'CONNECTED')

class Project(Kernel):

    def _call_of(self, user, role=None, states=ACTIVE):
        for c in self.calls.values():
            if c.state not in states:
                continue
            if role == 'caller' and c.caller != user:
                continue
            if role == 'callee' and c.callee != user:
                continue
            if role is None and user not in (c.caller, c.callee):
                continue
            return c
        return None

    def _trunk_endpoint(self, name):
        link, timeslot = self.trunks[name]
        return Endpoint(link, timeslot)

    def _pick_trunk(self, c):
        for name in self.trunks:
            if self.pool.acquire(c.call_id, [f'user:{c.caller}', f'trunk:{name}']):
                return name
        return None

    def finish(self, c, reason):
        """幂等结束：断话路、释放归属、取消计时、写一条话单；重复调用不再修改。"""
        if c.state == 'ENDED':
            return False
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = 'ENDED'
        c.reason = reason
        c.end_ms = self.now
        self.records.append(make_record(c))
        for user in (c.caller, c.callee):
            if user in self.hooks and self.hooks[user]:
                self.waiting.add(user)
        return True

    def answer(self, c):
        """被叫应答或外线应答：connect_pair成功后进入CONNECTED并记录answer_ms。"""
        if c.state != 'RINGING':
            return False
        caller = self.endpoints[c.caller]
        other = self._trunk_endpoint(c.trunk) if c.trunk else self.endpoints.get(c.callee)
        if not connect_pair(c.call_id, caller, other, self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return False
        c.state = 'CONNECTED'
        c.answer_ms = self.now
        self.cancel(c)
        return True

    def dial(self, c):
        """对当前digits做号码分析：继续收号、结束，或申请被叫/中继后进入RINGING。"""
        if c.state != 'COLLECTING':
            return False
        verdict = resolve(c.digits, c.caller, self.users, self.routes)
        kind = verdict['kind']
        if kind == 'INCOMPLETE':
            return False
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return False
        if kind == 'LOCAL':
            target = verdict['target']
            if self.hooks.get(target, 0) or target in self.waiting:
                self.finish(c, 'USER_BUSY')
                return False
            if not self.pool.acquire(c.call_id, [f'user:{c.caller}', f'user:{target}']):
                self.finish(c, 'USER_BUSY')
                return False
            c.callee = target
        else:
            if verdict.get('group') != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return False
            trunk = self._pick_trunk(c)
            if trunk is None:
                self.finish(c, 'NO_TRUNK')
                return False
            c.trunk = trunk
            c.callee = verdict['target']
        self.cancel(c)
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)
        return True

    def handle(self, e):
        kind = e['kind']
        if kind == 'OFFHOOK':
            self._offhook(e['user'])
        elif kind == 'ONHOOK':
            self._onhook(e['user'])
        elif kind == 'DIGIT':
            self._digit(e['user'], e['value'])
        elif kind in ('ANSWER', 'HANGUP'):
            self._external(kind, e.get('call_id'))
        elif kind == 'TIMEOUT':
            self._timeout(e)

    def _offhook(self, user):
        if user in self.waiting or self.hooks.get(user, 0):
            return
        ringing = self._call_of(user, role='callee', states=('RINGING',))
        self.hooks[user] = 1
        if ringing is not None:
            self.answer(ringing)
            return
        self.serial += 1
        c = Call(f'C{self.serial}', user, self.now)
        self.calls[c.call_id] = c
        if not self.pool.acquire(c.call_id, [f'user:{user}']):
            del self.calls[c.call_id]
            self.waiting.add(user)
            return
        self.arm(c, 'DIAL', DIAL_MS)

    def _onhook(self, user):
        self.hooks[user] = 0
        self.waiting.discard(user)
        c = self._call_of(user)
        if c is None:
            return
        self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')

    def _digit(self, user, value):
        c = self._call_of(user, role='caller', states=('COLLECTING',))
        if c is None:
            return
        c.digits += value
        self.dial(c)

    def _external(self, kind, call_id):
        c = self.calls.get(call_id)
        if c is None or c.state == 'ENDED' or not c.trunk:
            return
        if kind == 'ANSWER':
            self.answer(c)
        else:
            self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')

    def _timeout(self, e):
        c = self.calls.get(e.get('call_id'))
        if c is None or c.state == 'ENDED':
            return
        if e.get('token') != c.token or e.get('value') != c.timer_kind:
            return
        if c.state == 'COLLECTING' and c.timer_kind == 'DIAL':
            self.finish(c, 'DIAL_TIMEOUT')
        elif c.state == 'RINGING' and c.timer_kind == 'RING':
            self.finish(c, 'NO_ANSWER')
