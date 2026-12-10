"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        """结束一次呼叫并完成全部幂等清理。"""
        if c.state == "ENDED":
            return c

        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = "ENDED"
        c.reason = reason
        c.end_ms = self.now
        c.timer_kind = None

        for user in (c.caller, c.callee):
            if user in self.endpoints and self.hooks.get(user) == 1:
                self.waiting.add(user)

        self.records.append(make_record(c))
        return c

    def answer(self, c):
        """被叫应答后建立双向T/S连接并进入通话状态。"""
        if c.state != "RINGING":
            return c

        if c.trunk:
            link_id, timeslot = self.trunks[c.trunk]
            other = Endpoint(link_id, timeslot)
        else:
            other = self.endpoints[c.callee]

        caller_endpoint = self.endpoints[c.caller]
        if not connect_pair(c.call_id, caller_endpoint, other, self.tables):
            self.finish(c, "NETWORK_BUSY")
            return c

        self.cancel(c)
        c.state = "CONNECTED"
        c.answer_ms = self.now
        return c

    def dial(self, c):
        """处理当前完整号码并申请被叫资源或中继。"""
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result["kind"]

        if kind == "INCOMPLETE":
            return
        if kind in {"INVALID", "SELF_CALL"}:
            self.finish(c, kind)
            return

        if kind == "LOCAL":
            target = result["target"]
            if (
                target not in self.endpoints
                or target in self.waiting
                or self.hooks.get(target) != 0
            ):
                self.finish(c, "USER_BUSY")
                return
            if not self.pool.acquire(c.call_id, [f"user:{target}"]):
                self.finish(c, "USER_BUSY")
                return
            c.callee = target
        else:
            if result["group"] != "OUT":
                self.finish(c, "NO_ROUTE")
                return

            trunk = next(
                (
                    name
                    for name in self.trunks
                    if self.pool.owners.get(f"trunk:{name}") in (None, c.call_id)
                ),
                None,
            )
            if trunk is None:
                self.finish(c, "NO_TRUNK")
                return
            if not self.pool.acquire(c.call_id, [f"trunk:{trunk}"]):
                self.finish(c, "NO_TRUNK")
                return
            c.callee = c.digits
            c.trunk = trunk

        self.cancel(c)
        c.state = "RINGING"
        self.arm(c, "RING", RING_MS)
        return c

    def handle(self, e):
        """按事件到达顺序推进整机状态。"""
        kind = e["kind"]
        user = e.get("user")
        value = e.get("value")
        call_id = e.get("call_id")
        token = e.get("token")

        if kind == "OFFHOOK":
            self.hooks[user] = 1
            if user in self.waiting:
                return

            ringing = next(
                (
                    c
                    for c in self.calls.values()
                    if c.state == "RINGING" and not c.trunk and c.callee == user
                ),
                None,
            )
            if ringing is not None:
                self.answer(ringing)
                return

            if any(
                c.state != "ENDED" and user in (c.caller, c.callee)
                for c in self.calls.values()
            ):
                return

            self.serial += 1
            call = Call(f"C{self.serial}", user, self.now)
            self.calls[call.call_id] = call
            if not self.pool.acquire(call.call_id, [f"user:{user}"]):
                self.finish(call, "USER_BUSY")
                return
            self.arm(call, "DIAL", DIAL_MS)
            return

        if kind == "ONHOOK":
            self.hooks[user] = 0
            self.waiting.discard(user)

            related = [
                c
                for c in self.calls.values()
                if c.state != "ENDED" and user in (c.caller, c.callee)
            ]
            for call in related:
                reason = "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL"
                self.finish(call, reason)

            waiting_calls = [
                c
                for c in self.calls.values()
                if c.state == "RINGING" and c.callee == user
            ]
            for call in waiting_calls:
                self.finish(call, "CALLER_CANCEL")
            return

        if kind == "DIGIT":
            call = next(
                (
                    c
                    for c in self.calls.values()
                    if c.caller == user and c.state == "COLLECTING"
                ),
                None,
            )
            if call is None:
                return
            call.digits += value
            self.dial(call)
            return

        if kind == "ANSWER":
            call = self.calls.get(call_id)
            if call is not None and call.trunk and call.state == "RINGING":
                self.answer(call)
            return

        if kind == "HANGUP":
            call = self.calls.get(call_id)
            if call is None or not call.trunk or call.state == "ENDED":
                return
            reason = "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL"
            self.finish(call, reason)
            return

        if kind == "TIMEOUT":
            call = self.calls.get(call_id)
            if (
                call is None
                or call.state == "ENDED"
                or token != call.token
                or value != call.timer_kind
            ):
                return
            if call.state == "COLLECTING" and value == "DIAL":
                self.finish(call, "DIAL_TIMEOUT")
            elif call.state == "RINGING" and value == "RING":
                self.finish(call, "NO_ANSWER")
