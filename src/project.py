"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):

    # ---------- 内部工具 ----------
    def _call_of(self, user):
        """返回该用户当前仍在进行的呼叫（作为主叫或被叫）。"""
        for call in self.calls.values():
            if call.state == 'ENDED':
                continue
            if call.caller == user or call.callee == user:
                return call
        return None

    def _pick_trunk(self, call):
        """按 T1、T2 顺序选择第一个空闲中继并一次性占用。"""
        for name in self.trunks:
            key = f'trunk:{name}'
            if key not in self.pool.owners:
                if self.pool.acquire(call.call_id, [key]):
                    return name
        return None

    # ---------- 业务动作 ----------
    def finish(self, c, reason):
        """按README中的接口约定与验收场景实现。"""
        if c.state == 'ENDED':
            return
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = 'ENDED'
        c.reason = reason
        c.end_ms = self.now
        self.records.append(make_record(c))
        for user in (c.caller, c.callee):
            if user and self.hooks.get(user) == 1:
                self.waiting.add(user)

    def answer(self, c):
        """按README中的接口约定与验收场景实现。"""
        if c.state != 'RINGING':
            return
        self.cancel(c)
        caller_endpoint = self.endpoints[c.caller]
        if c.callee:
            callee_endpoint = self.endpoints[c.callee]
        else:
            link, slot = self.trunks[c.trunk]
            callee_endpoint = Endpoint(link, slot)
        if connect_pair(c.call_id, caller_endpoint, callee_endpoint, self.tables):
            c.state = 'CONNECTED'
            c.answer_ms = self.now
        else:
            self.finish(c, 'NETWORK_BUSY')

    def dial(self, c):
        """按README中的接口约定与验收场景实现。"""
        info = resolve(c.digits, c.caller, self.users, self.routes)
        kind = info['kind']

        if kind == 'INCOMPLETE':
            return
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return

        # 号码已完整：先停收号计时，再申请被叫或中继
        self.cancel(c)
        if kind == 'LOCAL':
            target = info['target']
            if self.hooks.get(target, 0) != 0 or target in self.waiting:
                self.finish(c, 'USER_BUSY')
                return
            if not self.pool.acquire(c.call_id, [f'user:{target}']):
                self.finish(c, 'USER_BUSY')
                return
            c.callee = target
        elif kind == 'TRUNK':
            if info.get('group') != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
            trunk = self._pick_trunk(c)
            if trunk is None:
                self.finish(c, 'NO_TRUNK')
                return
            c.trunk = trunk
        else:
            self.finish(c, 'INVALID')
            return

        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    # ---------- 事件分发 ----------
    def handle(self, e):
        """按README中的接口约定与验收场景实现。"""
        kind = e.get('kind')
        if kind in ('OFFHOOK', 'ONHOOK'):
            self._hook(e)
        elif kind == 'DIGIT':
            self._digit(e)
        elif kind in ('ANSWER', 'HANGUP'):
            self._external(e)
        elif kind == 'TIMEOUT':
            self._timeout(e)

    def _hook(self, e):
        user = e['user']
        value = 1 if e['kind'] == 'OFFHOOK' else 0
        if self.hooks.get(user) == value:
            return                                  # 重复采样不产生动作
        self.hooks[user] = value

        if user in self.waiting:
            if value == 0:
                self.waiting.discard(user)
            return

        if value == 1:
            call = self._call_of(user)
            if call and call.state == 'RINGING' and call.callee == user:
                self.answer(call)                   # 本地被叫摘机即应答
                return
            if call:
                return                              # 已在呼叫中，忽略重复摘机
            self.serial += 1
            new_call = Call(f'C{self.serial}', user, self.now)
            self.calls[new_call.call_id] = new_call
            self.pool.acquire(new_call.call_id, [f'user:{user}'])
            self.arm(new_call, 'DIAL', DIAL_MS)
        else:
            call = self._call_of(user)
            if call:
                reason = 'NORMAL_CLEAR' if call.state == 'CONNECTED' else 'CALLER_CANCEL'
                self.finish(call, reason)

    def _digit(self, e):
        user = e['user']
        call = self._call_of(user)
        if not call or call.state != 'COLLECTING' or call.caller != user:
            return                                  # 只收主叫在收号状态的数字
        call.digits += e['value']
        self.dial(call)

    def _external(self, e):
        call = self.calls.get(e.get('call_id'))
        if not call or call.state == 'ENDED':
            return
        if e['kind'] == 'ANSWER':
            if call.state == 'RINGING' and call.trunk:
                self.answer(call)
        else:
            if not call.trunk:
                return                              # ANSWER/HANGUP 只对外线呼叫生效
            if call.state == 'CONNECTED':
                self.finish(call, 'NORMAL_CLEAR')
            elif call.state in ('COLLECTING', 'RINGING'):
                self.finish(call, 'CALLER_CANCEL')

    def _timeout(self, e):
        call = self.calls.get(e.get('call_id'))
        if not call or call.state == 'ENDED':
            return
        if e.get('token') != call.token or e.get('value') != call.timer_kind:
            return                                  # 旧令牌或类型不符：原样忽略
        if e['value'] == 'DIAL' and call.state == 'COLLECTING':
            self.finish(call, 'DIAL_TIMEOUT')
        elif e['value'] == 'RING' and call.state == 'RINGING':
            self.finish(call, 'NO_ANSWER')
