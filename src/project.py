"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        """只清理一次呼叫，保留双方实际的摘挂机状态。"""
        if c.state == "ENDED":
            return
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = "ENDED"
        c.end_ms = self.now
        c.reason = reason
        for user in (c.caller, c.callee):
            if self.hooks.get(user):
                self.waiting.add(user)
        self.records.append(make_record(c))

    def answer(self, c):
        if c.state != "RINGING":
            return
        caller = self.endpoints[c.caller]
        peer = Endpoint(*self.trunks[c.trunk]) if c.trunk else self.endpoints[c.callee]
        if not connect_pair(c.call_id, caller, peer, self.tables):
            self.finish(c, "NETWORK_BUSY")
            return
        self.cancel(c)
        c.state = "CONNECTED"
        c.answer_ms = self.now

    def dial(self, c):
        if c.state != "COLLECTING":
            return
        route = resolve(c.digits, c.caller, self.users, self.routes)
        kind = route["kind"]
        if kind == "INCOMPLETE":
            return
        if kind == "LOCAL":
            target = route["target"]
            if (
                self.hooks[target]
                or target in self.waiting
                or not self.pool.acquire(c.call_id, [f"user:{target}"])
            ):
                self.finish(c, "USER_BUSY")
                return
            c.callee = target
        elif kind == "TRUNK":
            if route["group"] != "OUT":
                self.finish(c, "NO_ROUTE")
                return
            for trunk in sorted(self.trunks):
                if self.pool.acquire(c.call_id, [f"trunk:{trunk}"]):
                    c.trunk = trunk
                    break
            else:
                self.finish(c, "NO_TRUNK")
                return
        else:
            self.finish(c, kind)
            return

        self.cancel(c)
        c.state = "RINGING"
        self.arm(c, "RING", RING_MS)

    def handle(self, e):
        kind = e["kind"]
        if kind in ("OFFHOOK", "ONHOOK", "DIGIT"):
            user = e["user"]
            key = f"user:{user}"
            call = self.calls.get(self.pool.owners.get(key))
            if kind == "OFFHOOK":
                if self.hooks[user] or user in self.waiting:
                    return
                self.hooks[user] = 1
                if call is None:
                    self.serial += 1
                    call_id = f"C{self.serial}"
                    self.pool.acquire(call_id, [key])
                    call = Call(call_id, user, self.now)
                    self.calls[call_id] = call
                    self.arm(call, "DIAL", DIAL_MS)
                elif call.callee == user:
                    self.answer(call)
            elif kind == "ONHOOK":
                if not self.hooks[user]:
                    return
                self.hooks[user] = 0
                self.waiting.discard(user)
                if call is not None:
                    self.hangup(call)
            elif call is not None and call.caller == user and call.state == "COLLECTING":
                call.digits += e["value"]
                self.dial(call)
            return

        call = self.calls.get(e["call_id"])
        if call is None or call.state == "ENDED":
            return
        if kind == "TIMEOUT":
            if call.token != e["token"] or call.timer_kind != e["value"]:
                return
            if call.state == "COLLECTING" and call.timer_kind == "DIAL":
                self.finish(call, "DIAL_TIMEOUT")
            elif call.state == "RINGING" and call.timer_kind == "RING":
                self.finish(call, "NO_ANSWER")
        elif call.trunk:
            if kind == "ANSWER":
                self.answer(call)
            elif kind == "HANGUP":
                self.hangup(call)

    def hangup(self, call):
        reason = "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL"
        self.finish(call, reason)
