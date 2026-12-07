"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):

    def _active_call_for_user(self, user):
        if user is None:
            return None
        key = f'user:{user}'
        call_id = self.pool.owners.get(key)
        if call_id is None:
            return None
        call = self.calls.get(call_id)
        if call is None or call.state == 'ENDED':
            return None
        return call

    def finish(self, c, reason):
        """按README中的接口约定与验收场景实现。"""
        if c.state == 'ENDED':
            return
        if c.call_id in self.tables.pairs:
            disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = 'ENDED'
        c.reason = reason
        c.end_ms = self.now
        self.records.append(make_record(c))
        for user in (c.caller, c.callee):
            if user in self.users and self.hooks.get(user) == 1:
                self.waiting.add(user)

    def answer(self, c):
        """按README中的接口约定与验收场景实现。"""
        if c.state != 'RINGING':
            return
        self.cancel(c)
        if c.trunk is not None:
            peer = Endpoint(*self.trunks[c.trunk])
        elif c.callee in self.endpoints:
            peer = self.endpoints[c.callee]
        else:
            self.finish(c, 'NETWORK_BUSY')
            return

        if connect_pair(c.call_id, self.endpoints[c.caller], peer, self.tables):
            c.state = 'CONNECTED'
            c.answer_ms = self.now
        else:
            self.finish(c, 'NETWORK_BUSY')

    def dial(self, c):
        """按README中的接口约定与验收场景实现。"""
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'INCOMPLETE':
            return
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return

        if kind == 'LOCAL':
            target = result['target']
            if target not in self.users:
                self.finish(c, 'INVALID')
                return
            if self.hooks.get(target, 0) != 0 or target in self.waiting:
                self.finish(c, 'USER_BUSY')
                return
            c.callee = target
            if not self.pool.acquire(c.call_id, [f'user:{target}']):
                self.finish(c, 'USER_BUSY')
                return
        elif kind == 'TRUNK':
            c.callee = result['target']
            if result.get('group') != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
            selected = None
            for trunk in ('T1', 'T2'):
                if self.pool.acquire(c.call_id, [f'trunk:{trunk}']):
                    selected = trunk
                    break
            if selected is None:
                self.finish(c, 'NO_TRUNK')
                return
            c.trunk = selected
        else:
            self.finish(c, 'INVALID')
            return

        self.cancel(c)
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    def handle(self, e):
        """按README中的接口约定与验收场景实现。"""
        kind = e.get('kind')

        if kind in ('OFFHOOK', 'ONHOOK'):
            user = e.get('user')
            if user not in self.users:
                return
            new_value = 1 if kind == 'OFFHOOK' else 0
            if self.hooks.get(user) == new_value:
                return
            self.hooks[user] = new_value

            if kind == 'ONHOOK':
                if user in self.waiting:
                    self.waiting.remove(user)
                    return
                c = self._active_call_for_user(user)
                if c is None:
                    return
                if c.state == 'CONNECTED':
                    self.finish(c, 'NORMAL_CLEAR')
                else:
                    self.finish(c, 'CALLER_CANCEL')
                return

            # OFFHOOK
            if user in self.waiting:
                return
            c = self._active_call_for_user(user)
            if c is not None:
                if c.state == 'RINGING' and user == c.callee:
                    self.answer(c)
                return
            if self.pool.owners.get(f'user:{user}') is not None:
                return

            self.serial += 1
            c = Call(f'C{self.serial}', user, self.now)
            self.calls[c.call_id] = c
            if not self.pool.acquire(c.call_id, [f'user:{user}']):
                self.calls.pop(c.call_id, None)
                return
            self.arm(c, 'DIAL', DIAL_MS)
            return

        if kind == 'DIGIT':
            user = e.get('user')
            c = self._active_call_for_user(user)
            if c is None or c.state != 'COLLECTING' or user != c.caller:
                return
            c.digits += str(e.get('value', ''))
            self.dial(c)
            return

        if kind in ('ANSWER', 'HANGUP'):
            call_id = e.get('call_id')
            c = self.calls.get(call_id)
            if c is None or c.state == 'ENDED' or c.trunk is None:
                return
            if kind == 'ANSWER':
                if c.state == 'RINGING':
                    self.answer(c)
            else:
                if c.state == 'CONNECTED':
                    self.finish(c, 'NORMAL_CLEAR')
                elif c.state == 'RINGING':
                    self.finish(c, 'CALLER_CANCEL')
            return

        if kind == 'TIMEOUT':
            call_id = e.get('call_id')
            c = self.calls.get(call_id)
            if c is None or c.state == 'ENDED':
                return
            if e.get('token') != c.token or e.get('value') != c.timer_kind:
                return
            if c.state == 'COLLECTING' and e.get('value') == 'DIAL':
                self.finish(c, 'DIAL_TIMEOUT')
            elif c.state == 'RINGING' and e.get('value') == 'RING':
                self.finish(c, 'NO_ANSWER')
