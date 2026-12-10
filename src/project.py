"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):

    # ---------------------------------------------------------------
    # 内部工具
    # ---------------------------------------------------------------
    def _call_of(self, user):
        """通过资源归属反查该分机当前的呼叫。"""
        call_id = self.pool.owners.get(f'user:{user}')
        return self.calls.get(call_id) if call_id else None

    def _endpoint(self, name):
        """分机落在链路0，中继落在链路1。"""
        if name in self.trunks:
            return Endpoint(*self.trunks[name])
        return self.endpoints[name]

    def _start(self, user):
        """空闲分机摘机：创建呼叫、占用主叫、开始收号。"""
        self.serial += 1
        call = Call(f'C{self.serial}', user, self.now)
        self.calls[call.call_id] = call
        self.pool.acquire(call.call_id, [f'user:{user}'])
        self.hooks[user] = 1
        self.arm(call, 'DIAL', DIAL_MS)
        return call

    def _to_ringing(self, call):
        self.cancel(call)
        call.state = 'RINGING'
        self.arm(call, 'RING', RING_MS)

    def _first_free_trunk(self, call_id):
        """按 T1、T2 顺序取第一个可用中继。"""
        for name in sorted(self.trunks):
            owner = self.pool.owners.get(f'trunk:{name}')
            if owner is None or owner == call_id:
                return name
        return None

    def _connect(self, call):
        """调用实验二的 connect_pair 建立真实双向话路。"""
        peer = call.trunk if call.trunk else call.callee
        return connect_pair(call.call_id, self._endpoint(call.caller),
                            self._endpoint(peer), self.tables)

    # ---------------------------------------------------------------
    # 任务接口
    # ---------------------------------------------------------------
    def finish(self, c, reason):
        """可重复调用：第一次释放话路与归属、写话单，之后不再改动。"""
        if c.state == 'ENDED':
            return
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        self.records.append(make_record(c))
        for name in (c.caller, c.callee):
            if name in self.users and self.hooks.get(name):
                self.waiting.add(name)

    def answer(self, c):
        """被叫摘机或外线应答：接通真实话路并记录应答时刻。"""
        if c.state != 'RINGING':
            return
        self.cancel(c)
        if self._connect(c):
            c.state = 'CONNECTED'
            c.answer_ms = self.now
        else:
            self.finish(c, 'NETWORK_BUSY')

    def dial(self, c):
        """收号后判号：继续收号、本地接续、出局选中继或直接结束。"""
        verdict = resolve(c.digits, c.caller, self.users, self.routes)
        kind = verdict['kind']
        if kind == 'INCOMPLETE':
            return
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return
        if kind == 'LOCAL':
            target = verdict['target']
            # 被叫必须挂机、不在等待挂机集合，且资源可一次性申请
            if self.hooks.get(target) or target in self.waiting:
                self.finish(c, 'USER_BUSY')
                return
            if not self.pool.acquire(c.call_id, [f'user:{target}']):
                self.finish(c, 'USER_BUSY')
                return
            c.callee = target
        elif kind == 'TRUNK':
            if verdict.get('group') != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
            trunk = self._first_free_trunk(c.call_id)
            if trunk is None or not self.pool.acquire(c.call_id, [f'trunk:{trunk}']):
                self.finish(c, 'NO_TRUNK')
                return
            c.trunk = trunk
        else:
            self.finish(c, 'INVALID')
            return
        self._to_ringing(c)

    def handle(self, e):
        """按 README 状态表分派事件；无关事件不得改变状态。"""
        kind = e['kind']
        user = e.get('user')

        if kind in ('OFFHOOK', 'ONHOOK'):
            # 等待挂机的用户只有真实 ONHOOK 才能回到空闲
            if user in self.waiting:
                if kind == 'ONHOOK':
                    self.hooks[user] = 0
                    self.waiting.discard(user)
                return
            call = self._call_of(user)
            if kind == 'OFFHOOK':
                self.hooks[user] = 1
                if call is None:
                    self._start(user)
                elif call.state == 'RINGING' and call.trunk is None and call.callee == user:
                    self.answer(call)
                return
            self.hooks[user] = 0
            if call is not None and call.state != 'ENDED':
                self.finish(call, 'NORMAL_CLEAR' if call.state == 'CONNECTED'
                            else 'CALLER_CANCEL')
            return

        if kind == 'DIGIT':
            call = self._call_of(user)
            if call is None or call.state != 'COLLECTING' or call.caller != user:
                return
            call.digits += e['value']
            self.dial(call)
            return

        if kind in ('ANSWER', 'HANGUP'):
            # ANSWER / HANGUP 只对外线生效，通过 call_id 关联
            call = self.calls.get(e.get('call_id'))
            if call is None or call.state == 'ENDED' or call.trunk is None:
                return
            if kind == 'ANSWER':
                self.answer(call)
            else:
                self.finish(call, 'NORMAL_CLEAR' if call.state == 'CONNECTED'
                            else 'CALLER_CANCEL')
            return

        if kind == 'TIMEOUT':
            call = self.calls.get(e.get('call_id'))
            if call is None or call.state == 'ENDED':
                return
            # 代次或类型不匹配说明定时器已被取消或替换
            if e.get('value') != call.timer_kind or e.get('token') != call.token:
                return
            if e['value'] == 'DIAL' and call.state == 'COLLECTING':
                self.finish(call, 'DIAL_TIMEOUT')
            elif e['value'] == 'RING' and call.state == 'RINGING':
                self.finish(call, 'NO_ANSWER')
