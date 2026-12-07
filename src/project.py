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
            return False

        if c.call_id in self.tables.pairs:
            disconnect_pair(c.call_id, self.tables)
        self.cancel(c)
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        for user in (c.caller, c.callee):
            if user in self.users and self.hooks.get(user):
                self.waiting.add(user)
        self.pool.release(c.call_id)
        self.records.append(make_record(c))
        return True

    def answer(self, c):
        """按README中的接口约定与验收场景实现。"""
        if c.state != 'RINGING':
            return False

        first = self.endpoints[c.caller]
        if c.trunk is None:
            second = self.endpoints[c.callee]
        else:
            link_id, timeslot = self.trunks[c.trunk]
            second = Endpoint(link_id, timeslot)

        if not connect_pair(c.call_id, first, second, self.tables):
            self.finish(c, 'NETWORK_BUSY')
            return False

        self.cancel(c)
        c.state = 'CONNECTED'
        c.answer_ms = self.now
        return True

    def dial(self, c):
        """按README中的接口约定与验收场景实现。"""
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result['kind']
        if kind == 'INCOMPLETE':
            return result
        if kind in ('INVALID', 'SELF_CALL'):
            self.finish(c, kind)
            return result

        if kind == 'LOCAL':
            target = result['target']
            target_ready = (
                target in self.users
                and self.hooks.get(target) == 0
                and target not in self.waiting
            )
            acquired = target_ready and self.pool.acquire(
                c.call_id,
                [f'user:{c.caller}', f'user:{target}'],
            )
            if not acquired:
                self.finish(c, 'USER_BUSY')
                return result
            c.callee = target
        else:
            if result.get('group') != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return result
            selected = None
            for trunk in self.trunks:
                if self.pool.acquire(
                    c.call_id,
                    [f'user:{c.caller}', f'trunk:{trunk}'],
                ):
                    selected = trunk
                    break
            if selected is None:
                self.finish(c, 'NO_TRUNK')
                return result
            c.trunk = selected

        self.cancel(c)
        c.state = 'RINGING'
        self.arm(c, 'RING', RING_MS)
        return result

    def _active_call_for(self, user):
        for call in self.calls.values():
            if call.state != 'ENDED' and user in (call.caller, call.callee):
                return call
        return None

    def handle(self, e):
        """按README中的接口约定与验收场景实现。"""
        kind = e['kind']
        user = e.get('user')
        call = self.calls.get(e.get('call_id'))

        if kind == 'OFFHOOK':
            if self.hooks.get(user):
                return
            self.hooks[user] = 1
            if user in self.waiting:
                return

            incoming = next(
                (
                    candidate for candidate in self.calls.values()
                    if candidate.state == 'RINGING'
                    and candidate.trunk is None
                    and candidate.callee == user
                ),
                None,
            )
            if incoming is not None:
                self.answer(incoming)
                return

            if self._active_call_for(user) is not None:
                return
            self.serial += 1
            call_id = f'C{self.serial}'
            if not self.pool.acquire(call_id, [f'user:{user}']):
                return
            new_call = Call(
                call_id=call_id,
                caller=user,
                start_ms=self.now,
            )
            self.calls[new_call.call_id] = new_call
            self.arm(new_call, 'DIAL', DIAL_MS)
            return

        if kind == 'ONHOOK':
            if not self.hooks.get(user):
                return
            active = self._active_call_for(user)
            self.hooks[user] = 0
            self.waiting.discard(user)
            if active is not None:
                reason = (
                    'NORMAL_CLEAR'
                    if active.state == 'CONNECTED'
                    else 'CALLER_CANCEL'
                )
                self.finish(active, reason)
            return

        if kind == 'DIGIT':
            call = next(
                (
                    candidate for candidate in self.calls.values()
                    if candidate.state == 'COLLECTING'
                    and candidate.caller == user
                ),
                None,
            )
            if call is not None:
                call.digits += e['value']
                self.dial(call)
            return

        if kind == 'ANSWER':
            if call is not None and call.trunk is not None:
                self.answer(call)
            return

        if kind == 'HANGUP':
            if call is not None and call.state != 'ENDED' and call.trunk is not None:
                reason = (
                    'NORMAL_CLEAR'
                    if call.state == 'CONNECTED'
                    else 'CALLER_CANCEL'
                )
                self.finish(call, reason)
            return

        if kind == 'TIMEOUT':
            if (
                call is None
                or call.state == 'ENDED'
                or e.get('token') != call.token
                or e.get('value') != call.timer_kind
            ):
                return
            if call.state == 'COLLECTING' and call.timer_kind == 'DIAL':
                self.finish(call, 'DIAL_TIMEOUT')
            elif call.state == 'RINGING' and call.timer_kind == 'RING':
                self.finish(call, 'NO_ANSWER')
