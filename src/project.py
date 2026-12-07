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
        if c.state == 'ENDED':
            return
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        for user in (c.caller, c.callee):
            if user in self.hooks and self.hooks[user]:
                self.waiting.add(user)
        self.records.append(make_record(c))

    def answer(self, c):
        """按README中的接口约定与验收场景实现。"""
        if c.state != 'RINGING':
            return
        peer = Endpoint(*self.trunks[c.trunk]) if c.trunk else self.endpoints[c.callee]
        if not connect_pair(c.call_id, self.endpoints[c.caller], peer, self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return
        self.cancel(c)
        c.state = 'CONNECTED'
        c.answer_ms = self.now

    def dial(self, c):
        """按README中的接口约定与验收场景实现。"""
        if c.state != 'COLLECTING':
            return
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'INCOMPLETE':
            return
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return
        if kind == 'LOCAL':
            target = result['target']
            if self.hooks[target] or target in self.waiting or not self.pool.acquire(c.call_id, ['user:' + target]):
                self.finish(c, 'USER_BUSY')
                return
            c.callee = target
        else:
            if result['group'] != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
            for trunk in self.trunks:
                if self.pool.acquire(c.call_id, ['trunk:' + trunk]):
                    c.trunk = trunk
                    c.callee = result['target']
                    break
            else:
                self.finish(c, 'NO_TRUNK')
                return
        self.cancel(c)
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    def handle(self, e):
        """按README中的接口约定与验收场景实现。"""
        kind, user = e['kind'], e.get('user')
        if kind == 'OFFHOOK':
            if self.hooks[user]:
                return
            self.hooks[user] = 1
            owner = self.pool.owners.get('user:' + user)
            if owner is not None:
                c = self.calls[owner]
                if c.callee == user and c.state == 'RINGING' and not c.trunk:
                    self.answer(c)
                return
            if user in self.waiting:
                return
            self.serial += 1
            c = Call('C' + str(self.serial), user, self.now)
            if self.pool.acquire(c.call_id, ['user:' + user]):
                self.calls[c.call_id] = c
                self.arm(c, 'DIAL', DIAL_MS)
        elif kind == 'ONHOOK':
            self.hooks[user] = 0
            self.waiting.discard(user)
            owner = self.pool.owners.get('user:' + user)
            if owner is not None:
                c = self.calls[owner]
                self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')
        elif kind == 'DIGIT':
            owner = self.pool.owners.get('user:' + user)
            if owner is not None:
                c = self.calls[owner]
                if c.caller == user and c.state == 'COLLECTING':
                    c.digits += e['value']
                    self.dial(c)
        else:
            c = self.calls.get(e.get('call_id'))
            if c is None or c.state == 'ENDED':
                return
            if kind == 'ANSWER' and c.trunk:
                self.answer(c)
            elif kind == 'HANGUP' and c.trunk:
                self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')
            elif kind == 'TIMEOUT' and e.get('token') == c.token and e.get('value') == c.timer_kind:
                if c.state == 'COLLECTING' and c.timer_kind == 'DIAL':
                    self.finish(c, 'DIAL_TIMEOUT')
                elif c.state == 'RINGING' and c.timer_kind == 'RING':
                    self.finish(c, 'NO_ANSWER')
