"""Apply exchange events to calls, resources, switch paths, and records."""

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

        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = "ENDED"
        c.end_ms = self.now
        c.reason = reason
        self.records.append(make_record(c))

        self.waiting.update(
            user for user in (c.caller, c.callee) if self.hooks.get(user)
        )

    def answer(self, c):
        if c.state != "RINGING":
            return

        if c.trunk is None:
            destination = self.endpoints[c.callee]
        else:
            destination = Endpoint(*self.trunks[c.trunk])
        if not connect_pair(c.call_id, self.endpoints[c.caller], destination, self.tables):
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
            callee = route["target"]
            if self.hooks[callee] or callee in self.waiting or not self.pool.acquire(
                c.call_id, [f"user:{callee}"]
            ):
                self.finish(c, "USER_BUSY")
                return
            c.callee = callee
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

    def handle(self, e):
        kind = e["kind"]
        if kind in ("OFFHOOK", "ONHOOK", "DIGIT"):
            self._handle_user_event(kind, e["user"], e["value"])
            return

        call = self.calls.get(e["call_id"])
        if call is None or call.state == "ENDED":
            return

        if kind == "TIMEOUT":
            if e["token"] != call.token or e["value"] != call.timer_kind:
                return
            if call.state == "COLLECTING" and call.timer_kind == "DIAL":
                self.finish(call, "DIAL_TIMEOUT")
            elif call.state == "RINGING" and call.timer_kind == "RING":
                self.finish(call, "NO_ANSWER")
        elif call.trunk is not None:
            if kind == "ANSWER":
                self.answer(call)
            elif kind == "HANGUP":
                self._hangup(call)

    def _handle_user_event(self, kind, user, value):
        key = f"user:{user}"
        call = self.calls.get(self.pool.owners.get(key))
        if kind == "DIGIT":
            if call is not None and call.caller == user and call.state == "COLLECTING":
                call.digits += value
                self.dial(call)
            return

        if kind == "ONHOOK":
            if self.hooks[user]:
                self.hooks[user] = 0
                self.waiting.discard(user)
                if call is not None:
                    self._hangup(call)
            return

        if self.hooks[user] or user in self.waiting:
            return
        self.hooks[user] = 1
        if call is not None:
            if call.callee == user:
                self.answer(call)
            return

        self.serial += 1
        call_id = f"C{self.serial}"
        self.pool.acquire(call_id, [key])
        call = Call(call_id, user, self.now)
        self.calls[call_id] = call
        self.arm(call, "DIAL", DIAL_MS)

    def _hangup(self, call):
        reason = "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL"
        self.finish(call, reason)
