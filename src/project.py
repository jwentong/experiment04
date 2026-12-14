"""学生需实现的呼叫控制层。"""

from src.kernel import Call
from src.kernel import Kernel
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):
    def finish(self, c, reason):
        """结束呼叫并释放占用资源。"""
        if c.state in ("ENDED", "ENDED_CANCELED") or c.call_id not in self.calls:
            return False
        caller_was_offhook = self.hooks.get(c.caller, 0) == 1
        c.reason = reason
        c.end_ms = self.now
        c.state = "ENDED"
        if c.call_id in self.tables.pairs:
            disconnect_pair(c.call_id, self.tables)
        self.cancel(c)
        self.pool.release(c.call_id)
        if caller_was_offhook:
            self.waiting.add(c.caller)
        if c.callee in self.users and self.hooks.get(c.callee, 0) == 1:
            self.waiting.add(c.callee)
        record = make_record(c)
        self.records.append(record)
        self.logs.append({"time_ms": self.now, "event": "finish", "call_id": c.call_id, "reason": reason})
        return True

    def answer(self, c):
        """接听呼叫。"""
        if c.state != "RINGING":
            return False
        if c.trunk:
            caller_ts = self.users.index(c.caller) + 1
            trunk_ts = self.trunks[c.trunk][1]
            ok = connect_pair(
                c.call_id,
                Endpoint(0, caller_ts),
                Endpoint(1, trunk_ts),
                self.tables,
            )
            if not ok:
                self.finish(c, "NETWORK_BUSY")
                return False
            c.answer_ms = self.now
            c.state = "CONNECTED"
            self.cancel(c)
            self.logs.append({"time_ms": self.now, "event": "answer", "call_id": c.call_id})
            return True
        return False

    def dial(self, c):
        """拨号处理：本地呼叫、拨号中、直拨中继和无路由。"""
        route = resolve(c.digits, c.caller, self.users, self.routes)

        if route["kind"] == "INVALID":
            self.finish(c, "INVALID")
            return False

        if route["kind"] == "INCOMPLETE":
            c.state = "COLLECTING"
            return True

        if route["kind"] == "SELF_CALL":
            self.finish(c, "SELF_CALL")
            return False

        if route["kind"] == "NO_ROUTE":
            self.finish(c, "NO_ROUTE")
            return False

        if route["kind"] == "LOCAL":
            target = route["target"]
            c.callee = target
            if target == c.caller or target in self.waiting or self.hooks.get(target, 0) != 0:
                self.finish(c, "USER_BUSY")
                return False
            if not self.pool.acquire(c.call_id, ["user:" + c.caller, "user:" + target]):
                self.finish(c, "USER_BUSY")
                return False
            self.cancel(c)
            c.state = "RINGING"
            self.arm(c, "RING", RING_MS)
            self.logs.append({"time_ms": self.now, "event": "dial", "call_id": c.call_id, "target": target})
            return True

        if route["kind"] == "TRUNK":
            target = route["target"]
            c.callee = target
            if route["group"] != "OUT":
                self.finish(c, "NO_ROUTE")
                return False
            trunk = None
            for key in sorted(self.trunks):
                if self.pool.acquire(c.call_id, ["user:" + c.caller, "trunk:" + key]):
                    trunk = key
                    break
            if trunk is None:
                self.finish(c, "NO_TRUNK")
                return False
            c.trunk = trunk
            self.cancel(c)
            c.state = "RINGING"
            self.arm(c, "RING", RING_MS)
            self.logs.append({"time_ms": self.now, "event": "dial", "call_id": c.call_id, "trunk": trunk})
            return True

        self.finish(c, "INVALID")
        return False

    def handle(self, e):
        """处理 OFFHOOK、DIGIT、ANSWER、HANGUP 和 TIMEOUT。"""
        kind = e["kind"]

        if kind == "OFFHOOK":
            user = e["user"]
            if user not in self.users:
                raise ValueError("unknown user")
            if user in self.waiting:
                return
            if self.hooks.get(user, 0) == 1:
                return

            ringing = next((
                c for c in self.calls.values()
                if c.callee == user and c.state == "RINGING" and c.trunk is None
            ), None)
            if ringing is not None:
                self.hooks[user] = 1
                caller_ts = self.users.index(ringing.caller) + 1
                target_ts = self.users.index(user) + 1
                ok = connect_pair(
                    ringing.call_id,
                    Endpoint(0, caller_ts),
                    Endpoint(0, target_ts),
                    self.tables,
                )
                if not ok:
                    self.finish(ringing, "NETWORK_BUSY")
                    return
                ringing.answer_ms = self.now
                ringing.state = "CONNECTED"
                self.cancel(ringing)
                self.logs.append({"time_ms": self.now, "event": "answer", "call_id": ringing.call_id})
                return

            if any(c.caller == user and c.state != "ENDED" for c in self.calls.values()):
                return
            self.serial += 1
            call_id = "C" + str(self.serial)
            c = Call(call_id, user, self.now)
            c.state = "COLLECTING"
            self.calls[call_id] = c
            self.hooks[user] = 1
            if not self.pool.acquire(call_id, ["user:" + user]):
                self.finish(c, "USER_BUSY")
                return
            self.arm(c, "DIAL", DIAL_MS)
            self.logs.append({"time_ms": self.now, "event": "offhook", "call_id": call_id, "caller": user})
            return

        if kind == "ONHOOK":
            user = e["user"]
            if user not in self.users:
                raise ValueError("unknown user")
            if self.hooks.get(user, 0) == 0:
                return
            self.hooks[user] = 0
            self.waiting.discard(user)
            call = next((
                c for c in self.calls.values()
                if c.state != "ENDED"
                and (c.caller == user or c.callee == user)
            ), None)
            if call is not None:
                reason = "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL"
                self.finish(call, reason)
            return

        if kind == "DIGIT":
            user = e["user"]
            digit = e["value"]
            c = next((call for call in self.calls.values()
                      if call.caller == user and call.state == "COLLECTING"
                      and call.end_ms is None), None)
            if c is None:
                return
            c.digits += digit
            self.logs.append({"time_ms": self.now, "event": "digit", "call_id": c.call_id, "digit": digit})
            route = resolve(c.digits, c.caller, self.users, self.routes)
            if route["kind"] in ("LOCAL", "TRUNK"):
                self.dial(c)
            elif route["kind"] in ("INVALID", "SELF_CALL", "NO_ROUTE"):
                self.dial(c)
            return

        if kind == "ANSWER":
            call_id = e.get("call_id")
            c = self.calls.get(call_id)
            if c is None:
                raise ValueError("unknown call")
            self.answer(c)
            return

        if kind == "HANGUP":
            call_id = e.get("call_id")
            c = self.calls.get(call_id)
            if c is None:
                raise ValueError("unknown call")
            if c.state == "CONNECTED":
                self.finish(c, "NORMAL_CLEAR")
            else:
                self.finish(c, "CALLER_CANCEL")
            return

        if kind == "TIMEOUT":
            call_id = e.get("call_id")
            c = self.calls.get(call_id)
            if c is None:
                return
            if e.get("token") != c.token or e.get("value") != c.timer_kind:
                return
            if c.state == "COLLECTING" and c.timer_kind == "DIAL":
                self.finish(c, "DIAL_TIMEOUT")
            elif c.state == "RINGING" and c.timer_kind == "RING":
                self.finish(c, "NO_ANSWER")
            return
