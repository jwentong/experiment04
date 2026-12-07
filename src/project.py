"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        """清理一次；对端真实摘机状态保留，必须挂机后才能复用。"""
        if c.state == 'ENDED':
            return
        owned_users = [key.removeprefix('user:') for key, owner in self.pool.owners.items()
                       if owner == c.call_id and key.startswith('user:')]
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        for user in owned_users:
            if self.hooks[user]:
                self.waiting.add(user)
        self.records.append(make_record(c))

    def answer(self, c):
        """先建立双向交换表，成功后才认定应答并取消振铃定时。"""
        if c.state != 'RINGING':
            return
        peer = Endpoint(*self.trunks[c.trunk]) if c.trunk is not None else self.endpoints[c.callee]
        if not connect_pair(c.call_id, self.endpoints[c.caller], peer, self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return
        self.cancel(c)
        c.answer_ms = self.now
        c.state = 'CONNECTED'

    def dial(self, c):
        """号码完整后申请目的资源；收号期间不重新启动总时限。"""
        if c.state != 'COLLECTING':
            return
        route = resolve(c.digits, c.caller, self.users, self.routes)
        kind = route['kind']
        if kind == 'INCOMPLETE':
            return
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return
        c.callee = route['target']
        if kind == 'LOCAL':
            if (self.hooks[c.callee] or c.callee in self.waiting
                    or not self.pool.acquire(c.call_id, ['user:' + c.callee])):
                self.finish(c, 'USER_BUSY')
                return
        else:
            if route['group'] != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
            for trunk in sorted(self.trunks):
                if self.pool.acquire(c.call_id, ['trunk:' + trunk]):
                    c.trunk = trunk
                    break
            else:
                self.finish(c, 'NO_TRUNK')
                return
        self.cancel(c)
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    def handle(self, e):
        """由资源归属关联本地事件，由call_id关联外线及定时事件。"""
        kind = e['kind']
        user = e.get('user')
        if kind in ('OFFHOOK', 'ONHOOK', 'DIGIT'):
            owner = self.pool.owners.get('user:' + user)
            c = self.calls.get(owner)
            if kind == 'OFFHOOK':
                if self.hooks[user]:
                    return
                self.hooks[user] = 1
                if user in self.waiting:
                    return
                if c is not None:
                    if c.state == 'RINGING' and c.trunk is None and c.callee == user:
                        self.answer(c)
                    return
                self.serial += 1
                c = Call(f'C{self.serial}', user, self.now)
                if not self.pool.acquire(c.call_id, ['user:' + user]):
                    return
                self.calls[c.call_id] = c
                self.arm(c, 'DIAL', DIAL_MS)
            elif kind == 'ONHOOK':
                if not self.hooks[user]:
                    return
                self.hooks[user] = 0
                self.waiting.discard(user)
                if c is not None:
                    self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')
            elif c is not None and c.caller == user and c.state == 'COLLECTING':
                c.digits += e['value']
                self.dial(c)
            return

        c = self.calls.get(e.get('call_id'))
        if c is None or c.state == 'ENDED':
            return
        if kind == 'ANSWER' and c.trunk is not None:
            self.answer(c)
        elif kind == 'HANGUP' and c.trunk is not None:
            self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')
        elif kind == 'TIMEOUT':
            if e.get('token') != c.token or e.get('value') != c.timer_kind:
                return
            if c.state == 'COLLECTING' and c.timer_kind == 'DIAL':
                self.finish(c, 'DIAL_TIMEOUT')
            elif c.state == 'RINGING' and c.timer_kind == 'RING':
                self.finish(c, 'NO_ANSWER')
