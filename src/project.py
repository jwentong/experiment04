"""学生需实现的呼叫控制层。"""

from src.kernel import Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project:

    def finish(self, c, reason):
        """结束呼叫并释放占用资源。"""
        if c.state in ("ENDED", "ENDED_CANCELED"):
            return False

        c.reason = reason
        c.end_ms = self.now
        c.state = "ENDED"

        if c.answer_ms is None:
            c.answer_ms = None

        if c.call_id in self.tables.pairs:
            disconnect_pair(c.call_id, self.tables)

        self.pool.release(c.call_id)

        record = make_record(c)
        self.records.append(record)
        self.logs.append({"time_ms": self.now, "event": "finish", "call_id": c.call_id, "reason": reason})
        return True

    def answer(self, c):
        """接听呼叫。"""
        if c.state != "RINGING":
            return False

        c.answer_ms = self.now
        c.state = "CONNECTED"
        self.cancel(c)
        self.logs.append({"time_ms": self.now, "event": "answer", "call_id": c.call_id})
        return True

    def dial(self, c):
        """拨号处理：本地呼叫、拨号中、直拨中继和无路由。"""
        route = resolve(c.digits, c.caller, self.users, self.routes)

        if route["kind"] == "INVALID":
            c.reason = "INVALID"
            c.state = "ENDED"
            c.end_ms = self.now
            c.answer_ms = None
            self.records.append(make_record(c))
            return False

        if route["kind"] == "INCOMPLETE":
            c.digits = c.digits
            c.state = "COLLECTING"
            return True

        if route["kind"] == "SELF_CALL":
            c.reason = "SELF_CALL"
            c.state = "ENDED"
            c.end_ms = self.now
            c.answer_ms = None
            self.records.append(make_record(c))
            return False

        if route["kind"] == "NO_ROUTE":
            c.reason = "NO_ROUTE"
            c.state = "ENDED"
            c.end_ms = self.now
            c.answer_ms = None
            self.records.append(make_record(c))
            return False

        if route["kind"] == "LOCAL":
            target = route["target"]
            c.called = target

            if not self.pool.acquire(c.call_id, ["user:" + c.caller, "user:" + target]):
                c.reason = "USER_BUSY"
                c.state = "ENDED"
                c.end_ms = self.now
                c.answer_ms = None
                self.records.append(make_record(c))
                return False

            c.state = "RINGING"
            c.token = c.token + 1
            c.timer_kind = "RING"
            self.arm(c, "RING", RING_MS)

            self.hooks[target] = self.hooks.get(target, 0) + 1
            self.logs.append({"time_ms": self.now, "event": "dial", "call_id": c.call_id, "target": target})
            return True

        if route["kind"] == "TRUNK":
            target = route["target"]
            c.called = target

            available = [key for key in sorted(self.trunks) if self.pool.acquire(c.call_id, ["trunk:" + key])]
            if not available:
                c.reason = "NO_TRUNK"
                c.state = "ENDED"
                c.end_ms = self.now
                c.answer_ms = None
                self.records.append(make_record(c))
                return False

            trunk = available[0]
            c.trunk = trunk
            c.state = "RINGING"
            c.token = c.token + 1
            c.timer_kind = "RING"
            self.arm(c, "RING", RING_MS)
            self.logs.append({"time_ms": self.now, "event": "dial", "call_id": c.call_id, "trunk": trunk})
            return True

        c.reason = "INVALID"
        c.state = "ENDED"
        c.end_ms = self.now
        c.answer_ms = None
        self.records.append(make_record(c))
        return False

    def handle(self, e):
        """处理 OFFHOOK、DIGIT、ANSWER、HANGUP 和 TIMEOUT。"""
        kind = e["kind"]

        if kind == "OFFHOOK":
            user = e["user"]
            if user not in self.users:
                raise ValueError("unknown user")

            call_id = e.get("call_id") or "C" + str(self.serial + 1)
            self.serial += 1
            c = Call(call_id, user, self.now)
            self.calls[call_id] = c
            self.logs.append({"time_ms": self.now, "event": "offhook", "call_id": call_id, "caller": user})
            return

        if kind == "DIGIT":
            user = e["user"]
            digit = e["value"]
            c = next((call for call in self.calls.values()
                      if call.caller == user and call.state in ("COLLECTING", "DIGITS")
                      and call.end_ms is None), None)
            if c is None:
                raise ValueError("no active collecting call")

            c.digits += digit
            c.state = "DIGITS"
            self.cancel(c)
            self.arm(c, "DIAL", DIAL_MS)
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
            self.finish(c, "NORMAL_CLEAR")
            return

        if kind == "TIMEOUT":
            call_id = e.get("call_id")
            c = self.calls.get(call_id)
            if c is None:
                return

            if e.get("token") != c.token:
                return

            if e.get("value") == "DIAL":
                self.dial(c)
            elif e.get("value") == "RING":
                c.reason = "NO_ANSWER"
                c.state = "ENDED"
                c.end_ms = self.now
                c.answer_ms = None
                if c.call_id in self.tables.pairs:
                    disconnect_pair(c.call_id, self.tables)
                self.pool.release(c.call_id)
                self.records.append(make_record(c))
                self.logs.append({"time_ms": self.now, "event": "timeout", "call_id": c.call_id, "reason": "NO_ANSWER"})
            elif e.get("value") == "DIAL_TIMEOUT":
                c.reason = "DIAL_TIMEOUT"
                c.state = "ENDED"
                c.end_ms = self.now
                c.answer_ms = None
                self.records.append(make_record(c))
            return
