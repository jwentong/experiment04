"""把分机事件、出局中继和 T/S 话路交给同一呼叫状态机管理。"""
from src.config import DIAL_MS, RING_MS
from src.kernel import Call, Kernel
from src.records import make_record
from src.routing import resolve
from src.switch_connections import connect_pair, disconnect_pair
from src.switch_models import Endpoint


class Project(Kernel):
    def finish(self, c, reason):
        if c.state == "ENDED":
            return

        # 释放资源前检查归属。仍在摘机的本地端点须等到真实挂机。
        for user in (c.caller, c.callee):
            if self.hooks.get(user) and self.pool.owners.get(f"user:{user}") == c.call_id:
                self.waiting.add(user)
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = "ENDED"
        c.reason = reason
        c.end_ms = self.now
        self.records.append(make_record(c))

    def answer(self, c):
        if c.state != "RINGING":
            return
        source = self.endpoints[c.caller]
        if c.trunk is None:
            destination = self.endpoints[c.callee]
        else:
            destination = Endpoint(*self.trunks[c.trunk])

        if not connect_pair(c.call_id, source, destination, self.tables):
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
        if kind in ("INVALID", "SELF_CALL"):
            self.finish(c, kind)
            return

        if kind == "LOCAL":
            target = route["target"]
            if (self.hooks[target] or target in self.waiting
                    or not self.pool.acquire(c.call_id, [f"user:{target}"])):
                self.finish(c, "USER_BUSY")
                return
            c.callee = target
        else:
            if route["group"] != "OUT":
                self.finish(c, "NO_ROUTE")
                return
            for trunk in self.trunks:
                if self.pool.acquire(c.call_id, [f"trunk:{trunk}"]):
                    c.trunk = trunk
                    break
            else:
                self.finish(c, "NO_TRUNK")
                return

        self.cancel(c)
        c.state = "RINGING"
        self.arm(c, "RING", RING_MS)

    def _line_event(self, kind, user, value):
        key = f"user:{user}"
        call = self.calls.get(self.pool.owners.get(key))
        if kind == "DIGIT":
            if call and call.caller == user and call.state == "COLLECTING":
                call.digits += value
                self.dial(call)
            return

        level = int(kind == "OFFHOOK")
        if self.hooks[user] == level:
            return
        self.hooks[user] = level
        if kind == "ONHOOK":
            self.waiting.discard(user)
            if call:
                self.finish(call, "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL")
        elif call:
            if call.callee == user:
                self.answer(call)
        elif user not in self.waiting:
            new_id = f"C{self.serial + 1}"
            if self.pool.acquire(new_id, [key]):
                self.serial += 1
                call = Call(new_id, user, self.now)
                self.calls[new_id] = call
                self.arm(call, "DIAL", DIAL_MS)

    def handle(self, e):
        kind = e["kind"]
        if kind in ("OFFHOOK", "ONHOOK", "DIGIT"):
            self._line_event(kind, e["user"], e.get("value"))
            return

        call = self.calls.get(e.get("call_id"))
        if call is None or call.state == "ENDED":
            return
        if kind == "TIMEOUT":
            if e.get("token") != call.token or e.get("value") != call.timer_kind:
                return
            if call.state == "COLLECTING" and call.timer_kind == "DIAL":
                self.finish(call, "DIAL_TIMEOUT")
            elif call.state == "RINGING" and call.timer_kind == "RING":
                self.finish(call, "NO_ANSWER")
        elif call.trunk is not None:
            if kind == "ANSWER":
                self.answer(call)
            elif kind == "HANGUP":
                self.finish(call, "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL")
