"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def _endpoint(self, key):
        kind, name = key.split(':', 1)
        return self.endpoints[name] if kind == 'user' else Endpoint(*self.trunks[name])

    def _reserved(self, c):
        """本呼叫按状态实际占用的资源键；本地被叫用用户键，出局被叫用中继键。"""
        if c.state == 'COLLECTING':
            return ['user:' + c.caller]
        if c.state in ('RINGING', 'CONNECTED'):
            return ['user:' + c.caller] + (['user:' + c.callee] if c.callee in self.users
                                           else ['trunk:' + c.trunk])
        return []

    def _waiting(self, c):
        # 结束前把仍摘机、且曾由本呼叫占用的本地分机记入等待挂机，绝不强行改挂机标志。
        for key in self._reserved(c):
            if key.startswith('user:'):
                user = key.split(':', 1)[1]
                if self.hooks.get(user):
                    self.waiting.add(user)

    def _find(self, user, state):
        return next((c for c in self.calls.values() if c.caller == user and c.state == state), None)

    def _ringing_to(self, user):
        return next((c for c in self.calls.values() if c.state == 'RINGING' and c.callee == user), None)

    def _connected_of(self, user):
        return next((c for c in self.calls.values()
                     if c.state == 'CONNECTED' and user in (c.caller, c.callee)), None)

    def finish(self, c, reason):
        # 幂等终态：首次断开话路、释放归属、取消计时、标记并写话单，之后不再修改。
        if c.state == 'ENDED':
            return
        disconnect_pair(c.call_id, self.tables)
        self.cancel(c)
        self._waiting(c)
        self.pool.release(c.call_id)
        c.state = 'ENDED'
        c.reason = reason
        c.end_ms = self.now
        self.records.append(make_record(c))

    def answer(self, c):
        peer = 'trunk:' + c.trunk if c.trunk else 'user:' + c.callee
        try:
            ok = connect_pair(c.call_id, self._endpoint('user:' + c.caller),
                              self._endpoint(peer), self.tables)
        except ValueError:
            ok = False
        if not ok:
            # 交换网络拒绝：只结束本呼叫并清理归属，不触碰其他已接通呼叫。
            self.finish(c, 'NETWORK_BUSY')
            return
        self.cancel(c)
        c.state = 'CONNECTED'
        c.answer_ms = self.now

    def dial(self, c):
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'INCOMPLETE':
            return
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return
        if kind == 'LOCAL':
            target = result['target']
            # 被叫必须挂机、不在等待挂机且其用户资源未被他人占用。
            if self.hooks[target] or target in self.waiting or \
                    self.pool.owners.get('user:' + target, c.call_id) != c.call_id:
                self.finish(c, 'USER_BUSY')
                return
            if not self.pool.acquire(c.call_id, ['user:' + target]):
                self.finish(c, 'USER_BUSY')
                return
            c.callee = target
        elif kind == 'TRUNK':
            if result.get('group') != 'OUT':
                # 只有 OUT 中继组可达，其余组完成号码分析后没有可用路由。
                self.finish(c, 'NO_ROUTE')
                return
            # 按 T1、T2 顺序选择首个可用中继；振铃阶段即已占用。
            chosen = next((t for t in ('T1', 'T2') if self.pool.acquire(c.call_id, ['trunk:' + t])), None)
            if chosen is None:
                self.finish(c, 'NO_TRUNK')
                return
            c.trunk = chosen
        else:
            self.finish(c, 'NO_ROUTE')
            return
        self.cancel(c)
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)

    def handle(self, e):
        kind = e['kind']
        if kind == 'OFFHOOK':
            user = e['user']
            self.hooks[user] = 1
            if user in self.waiting:
                return
            if self._find(user, 'COLLECTING') or self._connected_of(user):
                return
            ringing = self._ringing_to(user)
            if ringing:
                self.answer(ringing)
                return
            self.serial += 1
            call = Call(f'C{self.serial}', user, self.now)
            self.calls[call.call_id] = call
            if not self.pool.acquire(call.call_id, ['user:' + user]):
                self.finish(call, 'USER_BUSY')
                return
            self.arm(call, 'DIAL', DIAL_MS)
            return
        if kind == 'ONHOOK':
            user = e['user']
            self.hooks[user] = 0
            if user in self.waiting:
                self.waiting.discard(user)
                return
            call = self._find(user, 'COLLECTING')
            if call:
                self.finish(call, 'CALLER_CANCEL')
                return
            call = self._connected_of(user)
            if call:
                self.finish(call, 'NORMAL_CLEAR')
                return
            call = self._ringing_to(user) or self._find(user, 'RINGING')
            if call:
                self.finish(call, 'CALLER_CANCEL')
            return
        if kind == 'DIGIT':
            call = self._find(e['user'], 'COLLECTING')
            if call:
                call.digits += e['value']
                self.dial(call)
            return
        if kind == 'ANSWER':
            call = self.calls.get(e.get('call_id'))
            if call is not None and call.state == 'RINGING' and call.trunk:
                self.answer(call)
            return
        if kind == 'HANGUP':
            call = self.calls.get(e.get('call_id'))
            if call is not None and call.state == 'CONNECTED' and call.trunk:
                self.finish(call, 'NORMAL_CLEAR')
            return
        if kind == 'TIMEOUT':
            call = self.calls.get(e.get('call_id'))
            if call is None or e.get('token') != call.token or e.get('value') != call.timer_kind:
                return
            if call.state == 'COLLECTING' and call.timer_kind == 'DIAL':
                self.finish(call, 'DIAL_TIMEOUT')
            elif call.state == 'RINGING' and call.timer_kind == 'RING':
                self.finish(call, 'NO_ANSWER')
