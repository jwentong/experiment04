"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):

    def _active_call_of(self, user):
        for c in self.calls.values():
            if c.state == "ENDED":
                continue
            if c.caller == user or c.callee == user:
                return c
        return None

    def _ringing_call_for_callee(self, user):
        for c in self.calls.values():
            if c.state == "RINGING" and c.callee == user:
                return c
        return None

    def finish(self, c, reason):
        if c.state == "ENDED":
            return
        if c.state == "CONNECTED":
            disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = "ENDED"
        c.end_ms = self.now
        c.reason = reason
        self.records.append(make_record(c))
        for u in (c.caller, c.callee):
            if u in self.hooks and self.hooks[u] == 1:
                self.waiting.add(u)

    def dial(self, c):
        self.cancel(c)
        c.state = "RINGING"
        self.arm(c, "RING", RING_MS)

    def answer(self, c):
        if c.state != "RINGING":
            return
        a = self.endpoints[c.caller]
        if c.trunk is not None:
            b = Endpoint(*self.trunks[c.trunk])
        else:
            b = self.endpoints[c.callee]
        ok = connect_pair(c.call_id, a, b, self.tables)
        if not ok:
            self.finish(c, "NETWORK_BUSY")
            return
        self.cancel(c)
        c.state = "CONNECTED"
        c.answer_ms = self.now

    def handle(self, e):
        kind = e["kind"]
        if kind == "OFFHOOK":
            self._on_offhook(e["user"])
        elif kind == "ONHOOK":
            self._on_onhook(e["user"])
        elif kind == "DIGIT":
            self._on_digit(e["user"], e["value"])
        elif kind == "ANSWER":
            self._on_external_answer(e["call_id"])
        elif kind == "HANGUP":
            self._on_external_hangup(e["call_id"])
        elif kind == "TIMEOUT":
            self._on_timeout(e["call_id"], e["token"], e["value"])

    def _on_offhook(self, user):
        ringing = self._ringing_call_for_callee(user)
        if ringing is not None:
            self.hooks[user] = 1
            self.answer(ringing)
            return
        if user in self.waiting or self.hooks.get(user) == 1:
            return
        self.serial += 1
        call_id = f"C{self.serial}"
        c = Call(call_id=call_id, caller=user, start_ms=self.now)
        if not self.pool.acquire(call_id, [f"user:{user}"]):
            return
        self.calls[call_id] = c
        self.hooks[user] = 1
        self.arm(c, "DIAL", DIAL_MS)

    def _on_onhook(self, user):
        self.hooks[user] = 0
        self.waiting.discard(user)
        c = self._active_call_of(user)
        if c is None:
            return
        reason = "NORMAL_CLEAR" if c.state == "CONNECTED" else "CALLER_CANCEL"
        self.finish(c, reason)

    def _on_digit(self, user, digit):
        c = self._active_call_of(user)
        if c is None or c.state != "COLLECTING" or c.caller != user:
            return
        c.digits += digit
        r = resolve(c.digits, c.caller, self.users, self.routes)
        if r["kind"] == "INCOMPLETE":
            return
        if r["kind"] == "INVALID":
            self.finish(c, "INVALID")
            return
        if r["kind"] == "SELF_CALL":
            self.finish(c, "SELF_CALL")
            return
        if r["kind"] == "LOCAL":
            target = r["target"]
            if self.hooks.get(target) == 1:
                self.finish(c, "USER_BUSY")
                return
            if not self.pool.acquire(c.call_id, [f"user:{target}"]):
                self.finish(c, "USER_BUSY")
                return
            c.callee = target
            self.dial(c)
            return
        if r["kind"] == "TRUNK":
            if r["group"] != "OUT":
                self.finish(c, "NO_ROUTE")
                return
            for t in ("T1", "T2"):
                if self.pool.acquire(c.call_id, [f"trunk:{t}"]):
                    c.trunk = t
                    c.callee = c.digits
                    self.dial(c)
                    return
            self.finish(c, "NO_TRUNK")

    def _on_external_answer(self, call_id):
        c = self.calls.get(call_id)
        if c is None or c.state != "RINGING" or c.trunk is None:
            return
        self.answer(c)

    def _on_external_hangup(self, call_id):
        c = self.calls.get(call_id)
        if c is None or c.trunk is None:
            return
        if c.state == "CONNECTED":
            self.finish(c, "NORMAL_CLEAR")
        elif c.state in ("COLLECTING", "RINGING"):
            self.finish(c, "CALLER_CANCEL")

    def _on_timeout(self, call_id, token, timer_kind):
        c = self.calls.get(call_id)
        if c is None:
            return
        if c.token != token or c.timer_kind != timer_kind:
            return
        if c.state == "COLLECTING" and timer_kind == "DIAL":
            self.finish(c, "DIAL_TIMEOUT")
        elif c.state == "RINGING" and timer_kind == "RING":
            self.finish(c, "NO_ANSWER")