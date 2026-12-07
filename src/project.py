"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

# 只有 OUT 中继组配置了物理中继；其余组完成号码分析后按无路由结束。
TRUNK_GROUPS = ('OUT',)


class Project(Kernel):

    def _endpoint_of(self, c):
        """呼叫对端的交换端点：本地被叫用其分机端点，出局用中继端口。"""
        if c.trunk is not None:
            link, slot = self.trunks[c.trunk]
            return Endpoint(link, slot)
        return self.endpoints[c.callee]

    def _call_as_caller(self, user, states=None):
        for c in self.calls.values():
            if c.caller == user and (states is None or c.state in states):
                return c
        return None

    def _call_as_callee(self, user, states=None):
        for c in self.calls.values():
            if c.callee == user and (states is None or c.state in states):
                return c
        return None

    def _call_of_user(self, user, states=None):
        """该用户以主叫或被叫身份参与的呼叫。"""
        c = self._call_as_caller(user, states)
        return c if c is not None else self._call_as_callee(user, states)

    def finish(self, c, reason):
        """断开话路、释放归属、取消计时、标记 ENDED 并写一条话单；可重复调用。"""
        if c.state == 'ENDED':
            return False
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        self.cancel(c)
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.records.append(make_record(c))
        # 仍摘机的本地用户进入等待，只有真实 ONHOOK 后才能再次使用。
        for user in (c.caller, c.callee):
            if user in self.users and self.hooks.get(user) == 1:
                self.waiting.add(user)
        return True

    def answer(self, c):
        """被叫应答：建立双向话路；交换网络拒绝时按 NETWORK_BUSY 清理。"""
        if c.state != 'RINGING':
            return False
        if not connect_pair(c.call_id, self.endpoints[c.caller], self._endpoint_of(c), self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return False
        c.state = 'CONNECTED'
        c.answer_ms = self.now
        self.cancel(c)
        return True

    def dial(self, c):
        """分析当前已收号码并推进呼叫状态。"""
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'INCOMPLETE':
            return
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return
        if kind == 'LOCAL':
            target = result['target']
            busy = self.hooks.get(target, 0) != 0 or target in self.waiting
            if busy or not self.pool.acquire(c.call_id, [f'user:{c.caller}', f'user:{target}']):
                self.finish(c, 'USER_BUSY')
                return
            c.callee = target
        elif kind == 'TRUNK':
            if result.get('group') not in TRUNK_GROUPS:
                self.finish(c, 'NO_ROUTE')
                return
            # 按 T1、T2 顺序取首个可用中继；申请失败不破坏已有呼叫的占用。
            for trunk in sorted(self.trunks):
                if self.pool.acquire(c.call_id, [f'user:{c.caller}', f'trunk:{trunk}']):
                    c.trunk = trunk
                    c.callee = result['target']
                    break
            else:
                self.finish(c, 'NO_TRUNK')
                return
        else:
            self.finish(c, 'INVALID')
            return
        # 号码完整：停止收号计时，进入振铃并等待应答。
        self.cancel(c)
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    def _on_offhook(self, user):
        if self.hooks.get(user, 0) == 1 or user in self.waiting:
            return  # 重复摘机，或仍在等待挂机
        ringing = self._call_as_callee(user, {'RINGING'})
        if ringing is not None:
            self.hooks[user] = 1
            self.answer(ringing)
            return
        if f'user:{user}' in self.pool.owners:
            return  # 资源仍被占用，不能新建呼叫
        self.hooks[user] = 1
        self.serial += 1
        c = Call(call_id=f'C{self.serial}', caller=user, start_ms=self.now)
        self.calls[c.call_id] = c
        self.pool.acquire(c.call_id, [f'user:{user}'])
        self.arm(c, 'DIAL', DIAL_MS)

    def _on_onhook(self, user):
        if self.hooks.get(user, 0) == 0:
            return  # 重复挂机
        self.hooks[user] = 0
        self.waiting.discard(user)
        c = self._call_of_user(user, {'COLLECTING', 'RINGING', 'CONNECTED'})
        if c is not None:
            self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')

    def handle(self, e):
        """分发用户事件、外线应答/挂机与超时。"""
        kind = e['kind']
        if kind == 'OFFHOOK':
            self._on_offhook(e['user'])
        elif kind == 'ONHOOK':
            self._on_onhook(e['user'])
        elif kind == 'DIGIT':
            c = self._call_as_caller(e['user'], {'COLLECTING'})
            if c is None:
                return  # 无关用户的数字忽略
            c.digits += e['value']
            self.dial(c)
        elif kind == 'ANSWER':
            c = self.calls.get(e['call_id'])
            if c is not None and c.state == 'RINGING' and c.trunk is not None:
                self.answer(c)
        elif kind == 'HANGUP':
            c = self.calls.get(e['call_id'])
            if c is not None and c.state != 'ENDED' and c.trunk is not None:
                self.finish(c, 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL')
        elif kind == 'TIMEOUT':
            c = self.calls.get(e['call_id'])
            if c is None or c.state == 'ENDED':
                return
            if e['token'] != c.token or e['value'] != c.timer_kind:
                return  # 旧 token 或类型不符，保持状态及资源不变
            if c.state == 'COLLECTING':
                self.finish(c, 'DIAL_TIMEOUT')
            elif c.state == 'RINGING':
                self.finish(c, 'NO_ANSWER')
