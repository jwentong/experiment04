"""Project：继承Kernel，实现号码分析、资源申请、接续控制、话单写入。"""

import itertools

from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):

    def __init__(self):
        super().__init__()
        self._call_seq = itertools.count(1)

    # ---------------- endpoint helpers ----------------

    def _endpoint_for_user(self, user):
        return Endpoint(0, self.users.index(user) + 1)

    def _endpoint_for_trunk(self, trunk):
        link, slot = self.trunks[trunk]
        return Endpoint(link, slot)

    def _active_call_for_user(self, user):
        for c in self.calls.values():
            if c.state != 'ENDED' and (c.caller == user or c.callee == user):
                return c
        return None

    # ---------------- call lifecycle ----------------

    def _finish_call(self, c, reason, ended_by=None):
        """结束呼叫：释放资源、断开话路、写话单，仍摘机用户进入 waiting。"""
        if c.state == 'ENDED':
            return
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        self.pool.release(c.call_id)
        if c.call_id in self.tables.pairs:
            disconnect_pair(c.call_id, self.tables)
        for u in (c.caller, c.callee):
            if u and u != ended_by and self.hooks.get(u) == 1:
                self.waiting.add(u)
        self.records.append(make_record(c))

    def finish(self, c, reason):
        self._finish_call(c, reason)

    def answer(self, c):
        """应答：建立话路，进入 CONNECTED；话路建失败则 NETWORK_BUSY。"""
        if c.state != 'RINGING':
            return
        self.cancel(c)
        if c.trunk:
            ep_a = self._endpoint_for_user(c.caller)
            ep_b = self._endpoint_for_trunk(c.trunk)
        else:
            ep_a = self._endpoint_for_user(c.caller)
            ep_b = self._endpoint_for_user(c.callee)
        if connect_pair(c.call_id, ep_a, ep_b, self.tables):
            c.state = 'CONNECTED'
            c.answer_ms = self.now
        else:
            c.reason = 'NETWORK_BUSY'
            self._finish_call(c, 'NETWORK_BUSY')

    def dial(self, c):
        """路由：按 resolve 结果申请资源并进入 RINGING，或结束呼叫。"""
        if c.state != 'COLLECTING':
            return
        result = resolve(c.digits, c.caller, self.users, self.routes)
        if result['kind'] == 'INVALID':
            c.reason = 'INVALID'
            self._finish_call(c, 'INVALID')
        elif result['kind'] == 'SELF_CALL':
            c.reason = 'SELF_CALL'
            self._finish_call(c, 'SELF_CALL')
        elif result['kind'] == 'LOCAL':
            self._route_local(c, result)
        elif result['kind'] == 'TRUNK':
            self._route_trunk(c, result)
        # INCOMPLETE: 继续收号

    def _route_local(self, c, result):
        target = result['target']
        if (target in self.waiting or self.hooks.get(target) == 1
                or not self.pool.acquire(c.call_id, [f'user:{target}'])):
            c.reason = 'USER_BUSY'
            self._finish_call(c, 'USER_BUSY')
            return
        c.callee = target
        c.state = 'RINGING'
        self.cancel(c)
        self.arm(c, 'RING', RING_MS)

    def _route_trunk(self, c, result):
        if result['group'] != 'OUT':
            c.reason = 'NO_ROUTE'
            self._finish_call(c, 'NO_ROUTE')
            return
        for trunk_name in self.trunks:
            if self.pool.acquire(c.call_id, [f'trunk:{trunk_name}']):
                c.callee = result['target']
                c.trunk = trunk_name
                c.state = 'RINGING'
                self.cancel(c)
                self.arm(c, 'RING', RING_MS)
                return
        c.reason = 'NO_TRUNK'
        self._finish_call(c, 'NO_TRUNK')

    # ---------------- event handler ----------------

    def handle(self, e):
        kind = e['kind']
        user = e.get('user')
        value = e.get('value')
        call_id = e.get('call_id')
        token = e.get('token')

        if kind == 'OFFHOOK':
            if user in self.waiting:
                return
            if self.hooks.get(user) == 1:
                return  # 重复摘机，忽略
            c = self._active_call_for_user(user)
            if c:
                if c.callee == user and c.state == 'RINGING':
                    self.hooks[user] = 1
                    self.answer(c)
                return  # 已有活跃呼叫，不再新建
            self.hooks[user] = 1
            call_id = f'C{next(self._call_seq)}'
            c = Call(call_id=call_id, caller=user, start_ms=self.now, digits='',
                     state='COLLECTING')
            self.calls[call_id] = c
            self.pool.acquire(call_id, [f'user:{user}'])
            self.arm(c, 'DIAL', DIAL_MS)

        elif kind == 'ONHOOK':
            self.hooks[user] = 0
            if user in self.waiting:
                self.waiting.discard(user)
            c = self._active_call_for_user(user)
            if c:
                reason = 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL'
                self._finish_call(c, reason, ended_by=user)

        elif kind == 'DIGIT':
            c = self._active_call_for_user(user)
            if not c or c.state != 'COLLECTING' or c.caller != user:
                return  # 无关用户数字忽略
            c.digits += value
            self.dial(c)

        elif kind == 'ANSWER':
            c = self.calls.get(call_id)
            if c and c.state == 'RINGING':
                self.answer(c)

        elif kind == 'HANGUP':
            c = self.calls.get(call_id)
            if c and c.state == 'RINGING':
                self._finish_call(c, 'CALLER_CANCEL')
            elif c and c.state == 'CONNECTED':
                self._finish_call(c, 'NORMAL_CLEAR')

        elif kind == 'TIMEOUT':
            c = self.calls.get(call_id)
            if not c or c.token != token or c.timer_kind != value:
                return  # 旧token或类型不符，保持不变
            if value == 'DIAL' and c.state == 'COLLECTING':
                c.reason = 'DIAL_TIMEOUT'
                self._finish_call(c, 'DIAL_TIMEOUT')
            elif value == 'RING' and c.state == 'RINGING':
                c.reason = 'NO_ANSWER'
                self._finish_call(c, 'NO_ANSWER')
