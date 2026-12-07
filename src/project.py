"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair
from src.hooks import detect_hook_events

class Project(Kernel):

    def finish(self, c, reason):
        """按README中的接口约定与验收场景实现。"""
        if c.state == "ENDED":
            return
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.end_ms = self.now
        c.reason = reason
        c.state = "ENDED"
        for user in (c.caller, c.callee):
            if user in self.hooks and self.hooks[user]:
                self.waiting.add(user)
        self.records.append(make_record(c))

    def answer(self, c):
        """按README中的接口约定与验收场景实现。"""
        if c.state != "RINGING":
            return False
        if c.trunk is not None:
            endpoint = Endpoint(*self.trunks[c.trunk])
        elif c.callee in self.endpoints:
            endpoint = self.endpoints[c.callee]
        else:
            return False
        if not connect_pair(c.call_id, self.endpoints[c.caller], endpoint, self.tables):
            self.finish(c, "NETWORK_BUSY")
            return False
        self.cancel(c)
        c.state = "CONNECTED"
        c.answer_ms = self.now
        return True

    def dial(self, c):
        """按README中的接口约定与验收场景实现。"""
        if c.state != "COLLECTING":
            return
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result["kind"]
        if kind == "INCOMPLETE":
            return
        if kind in ("INVALID", "SELF_CALL"):
            self.finish(c, kind)
            return

        if kind == "LOCAL":
            target = result["target"]
            if self.hooks[target] or target in self.waiting:
                self.finish(c, "USER_BUSY")
                return
            if not self.pool.acquire(c.call_id, [f"user:{c.caller}", f"user:{target}"]):
                self.finish(c, "USER_BUSY")
                return
            c.callee = target
        elif kind == "TRUNK":
            c.callee = result["target"]
            if result["group"] != "OUT":
                self.finish(c, "NO_ROUTE")
                return
            available = next(
                (name for name in self.trunks if f"trunk:{name}" not in self.pool.owners),
                None,
            )
            if available is None:
                self.finish(c, "NO_TRUNK")
                return
            if not self.pool.acquire(
                c.call_id, [f"user:{c.caller}", f"trunk:{available}"]
            ):
                self.finish(c, "NO_TRUNK")
                return
            c.trunk = available
        else:
            self.finish(c, "INVALID")
            return

        self.cancel(c)
        c.state = "RINGING"
        self.arm(c, "RING", RING_MS)

    def handle(self, e):
        """按README中的接口约定与验收场景实现。"""
        kind = e["kind"]
        user = e.get("user")

        if kind in ("OFFHOOK", "ONHOOK"):
            previous = dict(self.hooks)
            current = dict(self.hooks)
            current[user] = int(kind == "OFFHOOK")
            events = detect_hook_events(previous, current)
            if not events:
                return
            self.hooks = current

            if kind == "ONHOOK":
                if user in self.waiting:
                    self.waiting.remove(user)
                    return
                call_id = self.pool.owners.get(f"user:{user}")
                c = self.calls.get(call_id)
                if c is not None and c.state != "ENDED":
                    reason = "NORMAL_CLEAR" if c.state == "CONNECTED" else "CALLER_CANCEL"
                    self.finish(c, reason)
                return

            if user in self.waiting:
                return
            call_id = self.pool.owners.get(f"user:{user}")
            c = self.calls.get(call_id)
            if c is not None:
                if c.state == "RINGING" and c.callee == user:
                    self.answer(c)
                return

            self.serial += 1
            call = Call(f"C{self.serial}", user, self.now)
            if not self.pool.acquire(call.call_id, [f"user:{user}"]):
                return
            self.calls[call.call_id] = call
            self.arm(call, "DIAL", DIAL_MS)
            return

        if kind == "DIGIT":
            call_id = self.pool.owners.get(f"user:{user}")
            c = self.calls.get(call_id)
            if c is None or c.state != "COLLECTING" or c.caller != user:
                return
            c.digits += e["value"]
            self.dial(c)
            return

        call_id = e.get("call_id")
        c = self.calls.get(call_id)
        if c is None or c.state == "ENDED":
            return

        if kind == "TIMEOUT":
            if e.get("token") != c.token or e.get("value") != c.timer_kind:
                return
            if c.state == "COLLECTING" and c.timer_kind == "DIAL":
                self.finish(c, "DIAL_TIMEOUT")
            elif c.state == "RINGING" and c.timer_kind == "RING":
                self.finish(c, "NO_ANSWER")
            return

        if c.trunk is None:
            return
        if kind == "ANSWER" and c.state == "RINGING":
            self.answer(c)
        elif kind == "HANGUP":
            reason = "NORMAL_CLEAR" if c.state == "CONNECTED" else "CALLER_CANCEL"
            self.finish(c, reason)
