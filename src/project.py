"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        """断开话路、释放归属、取消计时、标记结束并写一条话单。"""
        if c.state == 'ENDED':
            return
        if c.call_id in self.tables.pairs:
            disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        self.records.append(make_record(c))
        for user in (c.caller, c.callee):
            if user in self.hooks and self.hooks.get(user) == 1:
                self.waiting.add(user)

    def answer(self, c):
        """被叫摘机或外线应答时建立双向 T/S 通道。"""
        if c.state != 'RINGING':
            return False
        if c.trunk is not None:
            link, slot = self.trunks[c.trunk]
            peer = Endpoint(link, slot)
        elif c.callee in self.endpoints:
            peer = self.endpoints[c.callee]
        else:
            self.finish(c, 'NETWORK_BUSY')
            return False
        if not connect_pair(c.call_id, self.endpoints[c.caller], peer, self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return False
        c.state = 'CONNECTED'
        c.answer_ms = self.now
        self.cancel(c)
        return True

    def dial(self, c):
        """对已收号码做分析并完成本地/出局资源申请。"""
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'INCOMPLETE':
            return
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return
        if kind == 'LOCAL':
            target = result['target']
            busy = target not in self.hooks or self.hooks.get(target, 0) != 0 or target in self.waiting
            if not busy:
                busy = not self.pool.acquire(c.call_id, [f'user:{target}'])
            if busy:
                self.finish(c, 'USER_BUSY')
                return
            c.callee = target
            self.cancel(c)
            c.state = 'RINGING'
            self.arm(c, 'RING', RING_MS)
            return
        if kind == 'TRUNK':
            if result.get('group') != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
            for name in self.trunks:
                if self.pool.acquire(c.call_id, [f'trunk:{name}']):
                    c.trunk = name
                    c.callee = c.digits
                    self.cancel(c)
                    c.state = 'RINGING'
                    self.arm(c, 'RING', RING_MS)
                    return
            self.finish(c, 'NO_TRUNK')

    def handle(self, e):
        """按事件类型推进呼叫状态机。"""
        kind = e['kind']
        user = e.get('user')
        if kind == 'OFFHOOK':
            if self.hooks.get(user, 0) == 1:
                return
            for c in self.calls.values():
                if c.state == 'RINGING' and c.trunk is None and c.callee == user:
                    self.hooks[user] = 1
                    self.answer(c)
                    return
            if any(c.caller == user and c.state != 'ENDED' for c in self.calls.values()):
                return
            self.serial += 1
            call_id = f'C{self.serial}'
            if not self.pool.acquire(call_id, [f'user:{user}']):
                return
            c = Call(call_id, user, self.now)
            self.calls[call_id] = c
            self.hooks[user] = 1
            self.arm(c, 'DIAL', DIAL_MS)
            return
        if kind == 'ONHOOK':
            self.hooks[user] = 0
            self.waiting.discard(user)
            for c in self.calls.values():
                if c.state != 'ENDED' and c.caller == user:
                    self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')
                    return
            for c in self.calls.values():
                if c.state in ('RINGING', 'CONNECTED') and c.trunk is None and c.callee == user:
                    self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')
                    return
            return
        if kind == 'DIGIT':
            for c in self.calls.values():
                if c.state == 'COLLECTING' and c.caller == user:
                    c.digits += e['value']
                    self.dial(c)
                    return
            return
        if kind == 'ANSWER':
            c = self.calls.get(e.get('call_id'))
            if c is not None and c.trunk is not None and c.state == 'RINGING':
                self.answer(c)
            return
        if kind == 'HANGUP':
            c = self.calls.get(e.get('call_id'))
            if c is None or c.trunk is None or c.state == 'ENDED':
                return
            if c.state == 'CONNECTED':
                self.finish(c, 'NORMAL_CLEAR')
            elif c.state == 'RINGING':
                self.finish(c, 'CALLER_CANCEL')
            return
        if kind == 'TIMEOUT':
            c = self.calls.get(e.get('call_id'))
            if c is None or c.state == 'ENDED':
                return
            if c.token != e.get('token') or c.timer_kind != e.get('value'):
                return
            if c.state == 'COLLECTING' and e['value'] == 'DIAL':
                self.finish(c, 'DIAL_TIMEOUT')
            elif c.state == 'RINGING' and e['value'] == 'RING':
                self.finish(c, 'NO_ANSWER')
