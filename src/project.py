"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def _trunk_endpoint(self, trunk):
        link, slot = self.trunks[trunk]
        return Endpoint(link, slot)

    def _call_of(self, user):
        """主叫的活动呼叫优先，其次是接通到该用户的本地被叫呼叫。"""
        for c in self.calls.values():
            if c.state != 'ENDED' and c.caller == user:
                return c
        for c in self.calls.values():
            if c.state == 'CONNECTED' and c.trunk is None and c.callee == user:
                return c
        return None

    def finish(self, c, reason):
        """可重复调用：首次断话路、放资源、停计时并写一条话单，之后不再改动。"""
        if c.state == 'ENDED':
            return
        if c.state == 'CONNECTED':
            disconnect_pair(c.call_id, self.tables)
        self.cancel(c)
        self.pool.release(c.call_id)
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        for user in (c.caller, c.callee):
            # 仍摘机的本地用户进入waiting，不能强行改其对端hooks。
            if user in self.hooks and self.hooks[user] == 1:
                self.waiting.add(user)
        self.records.append(make_record(c))

    def answer(self, c):
        """接通双方；交换网络拒绝时以NETWORK_BUSY清理。"""
        if c.state != 'RINGING':
            return
        peer = self._trunk_endpoint(c.trunk) if c.trunk else self.endpoints[c.callee]
        if not connect_pair(c.call_id, self.endpoints[c.caller], peer, self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return
        c.state = 'CONNECTED'
        c.answer_ms = self.now
        self.cancel(c)

    def dial(self, c):
        """DIAL是从摘机起的5000ms总时限，数字输入不重置。"""
        self.arm(c, 'DIAL', DIAL_MS)

    def _ring_local(self, c, target):
        busy = self.hooks.get(target) == 1 or target in self.waiting
        if busy or not self.pool.acquire(c.call_id, [f'user:{target}']):
            self.finish(c, 'USER_BUSY')
            return
        c.callee = target
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    def _seize_trunk(self, c, route):
        if route['group'] != 'OUT':
            self.finish(c, 'NO_ROUTE')
            return
        for trunk in self.trunks:
            if self.pool.acquire(c.call_id, [f'trunk:{trunk}']):
                c.trunk = trunk
                break
        if c.trunk is None:
            self.finish(c, 'NO_TRUNK')
            return
        c.callee = route['target']
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    def _collect(self, user, digit):
        c = next((x for x in self.calls.values() if x.caller == user and x.state == 'COLLECTING'), None)
        if c is None:
            return  # 已结束呼叫或无关用户的数字一律忽略
        c.digits += digit
        route = resolve(c.digits, user, self.users, self.routes)
        kind = route['kind']
        if kind == 'INCOMPLETE':
            return
        self.cancel(c)
        if kind == 'INVALID':
            self.finish(c, 'INVALID')
        elif kind == 'SELF_CALL':
            self.finish(c, 'SELF_CALL')
        elif kind == 'TRUNK':
            self._seize_trunk(c, route)
        else:
            self._ring_local(c, route['target'])

    def _timeout(self, call_id, kind, token):
        c = self.calls.get(call_id)
        if c is None or c.state == 'ENDED':
            return
        if c.token != token or c.timer_kind != kind:
            return  # 旧token或类型不符时状态与资源都不变
        self.finish(c, 'DIAL_TIMEOUT' if kind == 'DIAL' else 'NO_ANSWER')

    def _hook(self, user, offhook):
        target = 1 if offhook else 0
        if self.hooks.get(user) == target:
            return  # 重复摘挂机不得重复创建、接续或写话单
        self.hooks[user] = target
        if offhook:
            for c in self.calls.values():
                if c.state == 'RINGING' and c.trunk is None and c.callee == user:
                    self.answer(c)
                    return
            if user in self.waiting or self._call_of(user) is not None:
                return
            self.serial += 1
            c = Call(f'C{self.serial}', user, self.now)
            self.calls[c.call_id] = c
            if not self.pool.acquire(c.call_id, [f'user:{user}']):
                del self.calls[c.call_id]
                return
            self.dial(c)
        else:
            self.waiting.discard(user)
            c = self._call_of(user)
            if c is not None:
                self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')

    def handle(self, e):
        kind, user = e['kind'], e['user']
        if kind in ('OFFHOOK', 'ONHOOK'):
            self._hook(user, kind == 'OFFHOOK')
        elif kind == 'DIGIT':
            self._collect(user, e['value'])
        elif kind == 'ANSWER':
            c = self.calls.get(e['call_id'])
            if c is not None and c.trunk:  # ANSWER与HANGUP只对外线生效
                self.answer(c)
        elif kind == 'HANGUP':
            c = self.calls.get(e['call_id'])
            if c is not None and c.trunk:
                self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')
        elif kind == 'TIMEOUT':
            self._timeout(e['call_id'], e['value'], e['token'])
