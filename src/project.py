"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    # ---------- 辅助 ----------
    def _collecting_call(self, user):
        for c in self.calls.values():
            if c.state == "COLLECTING" and c.caller == user:
                return c
        return None

    def _incoming_ringing(self, user):
        for c in self.calls.values():
            if c.state == "RINGING" and c.callee == user:
                return c
        return None

    def _call_of_user(self, user):
        for c in self.calls.values():
            if c.state != "ENDED" and (c.caller == user or c.callee == user):
                return c
        return None

    # ---------- 业务 ----------
    def finish(self, c, reason):
        if c.state == "ENDED":
            return
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = "ENDED"
        c.reason = reason
        c.end_ms = self.now
        for u in (c.caller, c.callee):
            if u is not None and u in self.hooks and self.hooks[u] == 1:
                self.waiting.add(u)
        self.records.append(make_record(c))

    def answer(self, c):
        if c.state != "RINGING":
            return
        caller_ep = self.endpoints[c.caller]
        if c.trunk is not None:
            link, ts = self.trunks[c.trunk]
            callee_ep = Endpoint(link, ts)
        else:
            callee_ep = self.endpoints[c.callee]
        if connect_pair(c.call_id, caller_ep, callee_ep, self.tables):
            self.cancel(c)
            c.state = "CONNECTED"
            c.answer_ms = self.now
        else:
            self.finish(c, "NETWORK_BUSY")

    def dial(self, c):
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result["kind"]
        if kind == "INCOMPLETE":
            return
        if kind in ("INVALID", "SELF_CALL"):
            self.finish(c, kind)
            return
        if kind == "LOCAL":
            target = result["target"]
            if self.hooks.get(target) == 1 or target in self.waiting:
                self.finish(c, "USER_BUSY")
                return
            if not self.pool.acquire(c.call_id, ["user:%s" % target]):
                self.finish(c, "USER_BUSY")
                return
            c.callee = target
        elif kind == "TRUNK":
            if result.get("group") != "OUT":
                self.finish(c, "NO_ROUTE")
                return
            chosen = None
            for t in self.trunks:
                if self.pool.acquire(c.call_id, ["trunk:%s" % t]):
                    chosen = t
                    break
            if chosen is None:
                self.finish(c, "NO_TRUNK")
                return
            c.trunk = chosen
            c.callee = result["target"]
        self.cancel(c)
        c.state = "RINGING"
        self.arm(c, "RING", RING_MS)

    # ---------- 事件 ----------
    def handle(self, e):
        kind = e["kind"]
        if kind == "OFFHOOK":
            self._on_offhook(e)
        elif kind == "ONHOOK":
            self._on_onhook(e)
        elif kind == "DIGIT":
            self._on_digit(e)
        elif kind == "ANSWER":
            self._on_answer(e)
        elif kind == "HANGUP":
            self._on_hangup(e)
        elif kind == "TIMEOUT":
            self._on_timeout(e)

    def _on_offhook(self, e):
        user = e["user"]
        if self.hooks.get(user) == 1:      # 重复摘机采样，忽略
            return
        self.hooks[user] = 1
        if user in self.waiting:           # 仍未挂机，不能新建呼叫
            return
        incoming = self._incoming_ringing(user)
        if incoming is not None:           # 被叫摘机应答
            self.answer(incoming)
            return
        self.serial += 1
        c = Call("C%d" % self.serial, user, self.now)
        self.calls[c.call_id] = c
        self.pool.acquire(c.call_id, ["user:%s" % user])
        self.arm(c, "DIAL", DIAL_MS)

    def _on_onhook(self, e):
        user = e["user"]
        if self.hooks.get(user) != 1:
            return
        self.hooks[user] = 0
        if user in self.waiting:
            self.waiting.discard(user)
            return
        c = self._call_of_user(user)
        if c is None:
            return
        self.finish(c, "NORMAL_CLEAR" if c.state == "CONNECTED" else "CALLER_CANCEL")

    def _on_digit(self, e):
        c = self._collecting_call(e["user"])
        if c is None:
            return
        c.digits += e["value"]
        self.dial(c)

    def _on_answer(self, e):
        c = self.calls.get(e.get("call_id"))
        if c is None or c.state != "RINGING" or c.trunk is None:
            return
        self.answer(c)

    def _on_hangup(self, e):
        c = self.calls.get(e.get("call_id"))
        if c is None or c.state == "ENDED" or c.trunk is None:
            return
        self.finish(c, "NORMAL_CLEAR" if c.state == "CONNECTED" else "CALLER_CANCEL")

    def _on_timeout(self, e):
        c = self.calls.get(e.get("call_id"))
        if c is None or c.state == "ENDED":
            return
        if e.get("token") != c.token or e.get("value") != c.timer_kind:
            return
        if c.timer_kind == "DIAL" and c.state == "COLLECTING":
            self.finish(c, "DIAL_TIMEOUT")
        elif c.timer_kind == "RING" and c.state == "RINGING":
            self.finish(c, "NO_ANSWER")
