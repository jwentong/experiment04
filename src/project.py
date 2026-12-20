"""串联号码、资源、话路、超时和话单的整机业务。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS, TRUNKS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        """幂等结束呼叫：断话路、释放资源、取消计时并写话单。"""
        if c.state == 'ENDED':
            return
        if c.call_id in self.tables.pairs:
            disconnect_pair(c.call_id, self.tables)
        self.cancel(c)
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        self.pool.release(c.call_id)

        for user in (c.caller, c.callee):
            if not user:
                continue
            if user not in self.users:
                continue
            owner_key = f'user:{user}'
            if self.hooks.get(user) == 1 and self.pool.owners.get(owner_key) is None:
                self.waiting.add(user)
        self.records.append(make_record(c))

    def answer(self, c):
        """应答呼叫并尝试建立双向话路。"""
        if c.state != 'RINGING':
            return
        caller_index = self.users.index(c.caller)
        caller_endpoint = Endpoint(0, caller_index + 1)
        if c.trunk:
            link_id, timeslot = TRUNKS[c.trunk]
            callee_endpoint = Endpoint(link_id, timeslot)
        else:
            callee_index = self.users.index(c.callee)
            callee_endpoint = Endpoint(0, callee_index + 1)
        if not connect_pair(c.call_id, caller_endpoint, callee_endpoint, self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return
        self.cancel(c)
        c.state = 'CONNECTED'
        c.answer_ms = self.now

    def dial(self, c):
        """号码收全后进行号码分析与资源申请。"""
        route = resolve(c.digits, c.caller, self.users, self.routes)
        kind = route['kind']
        if kind == 'INCOMPLETE':
            return
        self.cancel(c)

        if kind == 'LOCAL':
            target = route['target']
            c.callee = target
            if (self.hooks.get(target) != 0
                    or target in self.waiting
                    or not self.pool.acquire(c.call_id, [f'user:{c.caller}', f'user:{target}'])):
                self.finish(c, 'USER_BUSY')
                return
            c.state = 'RINGING'
            self.arm(c, 'RING', RING_MS)
        elif kind == 'TRUNK':
            c.callee = route['target']
            if route.get('group') != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
            selected = None
            for trunk in ('T1', 'T2'):
                if self.pool.acquire(c.call_id, [f'user:{c.caller}', f'trunk:{trunk}']):
                    selected = trunk
                    break
            if selected is None:
                self.finish(c, 'NO_TRUNK')
                return
            c.trunk = selected
            c.state = 'RINGING'
            self.arm(c, 'RING', RING_MS)
        elif kind == 'NO_ROUTE':
            self.finish(c, 'NO_ROUTE')
        else:
            if kind == 'INVALID':
                reason = 'INVALID'
            elif kind == 'SELF_CALL':
                c.callee = route['target']
                reason = 'SELF_CALL'
            elif route.get('group') not in (None, 'OUT'):
                reason = 'NO_ROUTE'
            else:
                reason = 'NO_ROUTE'
            self.finish(c, reason)

    def handle(self, e):
        """按入队顺序处理用户事件、计时器、应答和挂机。"""
        kind = e['kind']
        user = e.get('user')

        if kind == 'OFFHOOK':
            if self.hooks.get(user) != 0 or user in self.waiting:
                return
            for call in self.calls.values():
                if call.callee == user and call.state == 'RINGING':
                    self.hooks[user] = 1
                    self.answer(call)
                    return
            if self.hooks.get(user) == 0:
                self.hooks[user] = 1
                self.serial += 1
                call_id = f'C{self.serial}'
                call = Call(call_id, user, self.now)
                self.calls[call_id] = call
                self.pool.acquire(call_id, [f'user:{user}'])
                self.arm(call, 'DIAL', DIAL_MS)
            return

        if kind == 'ONHOOK':
            if user in self.waiting:
                self.waiting.remove(user)
            self.hooks[user] = 0
            call = next((call for call in self.calls.values()
                         if call.state != 'ENDED'
                         and (call.caller == user or call.callee == user)), None)
            if call:
                reason = 'NORMAL_CLEAR' if call.state == 'CONNECTED' else 'CALLER_CANCEL'
                self.finish(call, reason)
            return

        if kind == 'DIGIT':
            call = next((call for call in self.calls.values()
                         if call.caller == user and call.state == 'COLLECTING'), None)
            if call:
                call.digits += e['value']
                route = resolve(call.digits, call.caller, self.users, self.routes)
                if route['kind'] == 'INCOMPLETE':
                    return
                self.dial(call)
            return

        if kind == 'ANSWER':
            call = self.calls.get(e.get('call_id'))
            if call and call.trunk:
                self.answer(call)
            return

        if kind == 'HANGUP':
            call = self.calls.get(e.get('call_id'))
            if call and call.trunk and call.state != 'ENDED':
                self.finish(call, 'NORMAL_CLEAR' if call.state == 'CONNECTED' else 'CALLER_CANCEL')
            return

        if kind == 'TIMEOUT':
            call = self.calls.get(e.get('call_id'))
            if not call:
                return
            if call.token != e.get('token') or call.timer_kind != e.get('value'):
                return
            if call.state == 'COLLECTING' and e['value'] == 'DIAL':
                self.finish(call, 'DIAL_TIMEOUT')
            elif call.state == 'RINGING' and e['value'] == 'RING':
                self.finish(call, 'NO_ANSWER')
