"""整机业务：号码分析、资源申请、T/S 接续、计时与话单，全部运行在 Kernel 的逻辑时钟上。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_connections import connect_pair, disconnect_pair
from src.switch_models import Endpoint

OUT_GROUP = 'OUT'


class Project(Kernel):
    # ---------- 查询辅助 ----------
    def _active_of(self, user):
        """返回该用户正在参与的未结束呼叫（作为主叫或被叫）。"""
        for c in self.calls.values():
            if c.state == 'ENDED':
                continue
            if c.caller == user:
                return c
            if c.trunk is None and c.callee == user:
                return c
        return None

    def _busy(self, user):
        return any(c.state != 'ENDED' and (c.caller == user or (c.trunk is None and c.callee == user))
                   for c in self.calls.values())

    # ---------- 生命周期 ----------
    def finish(self, c, reason):
        """幂等收尾：断开话路、释放归属、取消计时、写一条话单。"""
        if c.state == 'ENDED':
            return
        try:
            disconnect_pair(c.call_id, self.tables)
        except (KeyError, ValueError):
            pass
        self.pool.release(c.call_id)
        self.cancel(c)
        c.end_ms = self.now
        c.reason = reason
        c.state = 'ENDED'
        self.records.append(make_record(c))
        # 仍然摘机的本地用户进入等待挂机，只能由真实 ONHOOK 解除。
        for name in (c.caller, c.callee):
            if name in self.users and self.hooks.get(name) == 1 and not self._busy(name):
                self.waiting.add(name)

    def answer(self, c):
        """被叫应答（本地 OFFHOOK）或外线 ANSWER：接通交换网络后才计费。"""
        a = self.endpoints.get(c.caller)
        if c.trunk is not None:
            b = Endpoint(*self.trunks[c.trunk])
        else:
            b = self.endpoints.get(c.callee)
        ok = a is not None and b is not None and connect_pair(c.call_id, a, b, self.tables)
        if not ok:
            self.finish(c, 'NETWORK_BUSY')
            return
        self.cancel(c)
        c.answer_ms = self.now
        c.state = 'CONNECTED'

    # ---------- 收号与选路 ----------
    def dial(self, c):
        res = resolve(c.digits, c.caller, self.users, self.routes)
        kind = res.get('kind')
        if kind == 'INCOMPLETE':
            return                      # 继续收号，DIAL 计时不重置
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return
        if kind == 'LOCAL':
            target = res.get('target')
            c.callee = target
            if target not in self.users:
                self.finish(c, 'NO_SUCH_USER')
                return
            if self.hooks.get(target) == 1 or target in self.waiting:
                self.finish(c, 'USER_BUSY')
                return
            if not self.pool.acquire(c.call_id, [f'user:{c.caller}', f'user:{target}']):
                self.finish(c, 'USER_BUSY')
                return
            self._ring(c)
            return
        if kind == 'TRUNK':
            c.callee = c.digits
            if res.get('group') != OUT_GROUP:
                self.finish(c, 'NO_ROUTE')
                return
            for name in self.trunks:    # T1、T2 顺序取首个可用中继
                if self.pool.acquire(c.call_id, [f'user:{c.caller}', f'trunk:{name}']):
                    c.trunk = name
                    self._ring(c)
                    return
            self.finish(c, 'NO_TRUNK')
            return
        self.finish(c, 'INVALID')

    def _ring(self, c):
        self.cancel(c)                 # 号码已完整，撤销收号计时
        c.state = 'RINGING'
        self.arm(c, 'RING_TIMEOUT', RING_MS)

    # ---------- 事件分发 ----------
    def handle(self, e):
        if isinstance(e, dict):
            kind = e.get('kind')
        else:
            return
        if kind == 'TIMEOUT':
            self._timeout(e)
            return
        c = self.calls.get(e.get('call_id')) if e.get('call_id') else None
        if kind == 'OFFHOOK':
            self._offhook(e.get('user'))
        elif kind == 'ONHOOK':
            self._onhook(e.get('user'))
        elif kind == 'DIGIT':
            self._digit(e.get('user'), e.get('value'))
        elif kind == 'ANSWER':
            # 只有外线可以被 ANSWER
            if c is not None and c.state == 'RINGING' and c.trunk is not None:
                self.answer(c)
        elif kind == 'HANGUP':
            if c is not None and c.state != 'ENDED' and c.trunk is not None:
                self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')

    def _offhook(self, user):
        if user not in self.users:
            return
        if self.hooks.get(user) == 1:   # 重复摘机不重复建呼叫
            return
        self.hooks[user] = 1
        self.waiting.discard(user)
        for c in self.calls.values():   # 被叫摘机即应答
            if c.state == 'RINGING' and c.trunk is None and c.callee == user:
                self.answer(c)
                return
        self.serial += 1
        c = Call(f'C{self.serial}', user, self.now)
        self.calls[c.call_id] = c
        if not self.pool.acquire(c.call_id, [f'user:{user}']):
            self.finish(c, 'RESOURCE_BUSY')
            return
        self.arm(c, 'DIAL_TIMEOUT', DIAL_MS)

    def _onhook(self, user):
        if user not in self.users:
            return
        self.hooks[user] = 0
        self.waiting.discard(user)
        c = self._active_of(user)
        if c is None:
            return
        if c.state == 'CONNECTED':
            self.finish(c, 'NORMAL_CLEAR')
        elif c.caller == user:
            self.finish(c, 'CALLER_CANCEL')
        else:
            self.finish(c, 'CALLEE_CANCEL')

    def _digit(self, user, value):
        for c in self.calls.values():
            if c.state == 'COLLECTING' and c.caller == user:
                c.digits += value
                self.dial(c)
                return

    def _timeout(self, e):
        c = self.calls.get(e.get('call_id'))
        if c is None or c.state == 'ENDED':
            return
        # 旧 token 或类型不符的定时器直接丢弃，不改状态与资源
        if e.get('token') != c.token or e.get('value') != c.timer_kind:
            return
        kind = e.get('value')
        if kind == 'DIAL_TIMEOUT' and c.state == 'COLLECTING':
            self.finish(c, 'DIAL_TIMEOUT')
        elif kind == 'RING_TIMEOUT' and c.state == 'RINGING':
            self.finish(c, 'NO_ANSWER')
