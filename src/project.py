"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        """幂等地断开话路、释放资源并写入话单。"""
        if c.state == "ENDED":
            return

        owned_users = [
            key.removeprefix("user:")
            for key, owner in self.pool.owners.items()
            if owner == c.call_id and key.startswith("user:")
        ]
        disconnect_pair(c.call_id, self.tables)
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = "ENDED"
        c.end_ms = self.now
        c.reason = reason
        self.records.append(make_record(c))

        for user in owned_users:
            if self.hooks.get(user) == 1:
                self.waiting.add(user)

    def answer(self, c):
        """接通正在振铃的本地或外线呼叫。"""
        if c.state != "RINGING":
            return

        caller_endpoint = self.endpoints[c.caller]
        if c.trunk is None:
            callee_endpoint = self.endpoints.get(c.callee)
            if callee_endpoint is None:
                return
        else:
            trunk_endpoint = self.trunks.get(c.trunk)
            if trunk_endpoint is None:
                self.finish(c, "NETWORK_BUSY")
                return
            callee_endpoint = Endpoint(*trunk_endpoint)

        if not connect_pair(c.call_id, caller_endpoint, callee_endpoint, self.tables):
            self.finish(c, "NETWORK_BUSY")
            return

        c.state = "CONNECTED"
        c.answer_ms = self.now
        self.cancel(c)

    def dial(self, c):
        """分析收齐的号码并原子申请本地或中继资源。"""
        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result["kind"]
        if kind == "INCOMPLETE":
            return
        if kind in ("INVALID", "SELF_CALL"):
            self.finish(c, kind)
            return

        if kind == "LOCAL":
            target = result["target"]
            c.callee = target
            if self.hooks[target] != 0 or target in self.waiting:
                self.finish(c, "USER_BUSY")
                return
            if not self.pool.acquire(
                c.call_id,
                [f"user:{c.caller}", f"user:{target}"],
            ):
                self.finish(c, "USER_BUSY")
                return
        else:
            if result["group"] != "OUT":
                self.finish(c, "NO_ROUTE")
                return

            selected = None
            trunk_order = [
                trunk for trunk in ("T1", "T2") if trunk in self.trunks
            ]
            trunk_order.extend(
                trunk for trunk in self.trunks if trunk not in ("T1", "T2")
            )
            for trunk in trunk_order:
                if self.pool.acquire(
                    c.call_id,
                    [f"user:{c.caller}", f"trunk:{trunk}"],
                ):
                    selected = trunk
                    break
            if selected is None:
                self.finish(c, "NO_TRUNK")
                return
            c.trunk = selected
            c.callee = c.digits

        self.cancel(c)
        c.state = "RINGING"
        self.arm(c, "RING", RING_MS)

    def handle(self, e):
        """处理一个用户、外线或定时器事件。"""
        kind = e["kind"]

        if kind == "OFFHOOK":
            user = e["user"]
            if self.hooks[user] != 0 or user in self.waiting:
                return

            incoming = next(
                (
                    call
                    for call in self.calls.values()
                    if call.state == "RINGING"
                    and call.trunk is None
                    and call.callee == user
                    and self.pool.owners.get(f"user:{user}") == call.call_id
                ),
                None,
            )
            if incoming is not None:
                self.hooks[user] = 1
                self.answer(incoming)
                return

            call_id = f"C{self.serial + 1}"
            if not self.pool.acquire(call_id, [f"user:{user}"]):
                return
            self.serial += 1
            call = Call(call_id, user, self.now)
            self.calls[call_id] = call
            self.hooks[user] = 1
            self.arm(call, "DIAL", DIAL_MS)
            return

        if kind == "ONHOOK":
            user = e["user"]
            if self.hooks[user] != 1:
                return
            self.hooks[user] = 0
            self.waiting.discard(user)
            call = next(
                (
                    active
                    for active in self.calls.values()
                    if active.state != "ENDED"
                    and (
                        active.caller == user
                        or (active.trunk is None and active.callee == user)
                    )
                ),
                None,
            )
            if call is not None:
                reason = "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL"
                self.finish(call, reason)
            return

        if kind == "DIGIT":
            user = e["user"]
            call = next(
                (
                    active
                    for active in self.calls.values()
                    if active.caller == user and active.state == "COLLECTING"
                ),
                None,
            )
            if call is not None:
                call.digits += e["value"]
                self.dial(call)
            return

        if kind in ("ANSWER", "HANGUP"):
            call = self.calls.get(e["call_id"])
            if call is None or call.trunk is None:
                return
            if kind == "ANSWER":
                self.answer(call)
            else:
                reason = "NORMAL_CLEAR" if call.state == "CONNECTED" else "CALLER_CANCEL"
                self.finish(call, reason)
            return

        if kind == "TIMEOUT":
            call = self.calls.get(e["call_id"])
            if (
                call is None
                or call.state == "ENDED"
                or call.token != e["token"]
                or call.timer_kind != e["value"]
            ):
                return
            if call.timer_kind == "DIAL" and call.state == "COLLECTING":
                self.finish(call, "DIAL_TIMEOUT")
            elif call.timer_kind == "RING" and call.state == "RINGING":
                self.finish(call, "NO_ANSWER")
