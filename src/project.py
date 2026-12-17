"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):

    def _user_key(self, user):
        return f"user:{user}"

    def _trunk_key(self, trunk):
        return f"trunk:{trunk}"

    def _find_collecting_call(self, user):
        for c in self.calls.values():
            if c.state == "COLLECTING" and c.caller == user:
                return c
        return None

    def _find_ringing_call_for_callee(self, user):
        for c in self.calls.values():
            if (
                c.state == "RINGING"
                and c.trunk is None
                and c.callee == user
                and c.caller != user
            ):
                return c
        return None

    def _find_active_call_for_user(self, user):
        for c in self.calls.values():
            if c.state == "ENDED":
                continue
            if c.caller == user:
                return c
            if (
                c.trunk is None
                and c.callee == user
                and c.state in ("RINGING", "CONNECTED")
            ):
                return c
        return None

    def _mark_waiting_if_still_offhook(self, user):
        if user in self.users and self.hooks.get(user, 0) == 1:
            self.waiting.add(user)

    def finish(self, c, reason):
        """幂等结束呼叫：断话路、释放资源、取消计时、写一条话单。"""
        if c is None or c.state == "ENDED":
            return

        disconnect_pair(c.call_id, self.tables)
        self.cancel(c)
        self.pool.release(c.call_id)

        c.state = "ENDED"
        c.end_ms = self.now
        c.reason = reason
        self.records.append(make_record(c))

        # 仍摘机的本地用户进入 waiting，不强行改 hooks
        self._mark_waiting_if_still_offhook(c.caller)
        if c.trunk is None and c.callee in self.users:
            self._mark_waiting_if_still_offhook(c.callee)

    def answer(self, c):
        """本地被叫 OFFHOOK 或外线 ANSWER 后尝试接通。"""
        if c is None or c.state != "RINGING":
            return False

        caller_ep = self.endpoints.get(c.caller)
        if caller_ep is None:
            self.finish(c, "NETWORK_BUSY")
            return False

        if c.trunk is not None:
            if c.trunk not in self.trunks:
                self.finish(c, "NETWORK_BUSY")
                return False
            link_id, timeslot = self.trunks[c.trunk]
            callee_ep = Endpoint(link_id, timeslot)
        else:
            callee_ep = self.endpoints.get(c.callee)
            if callee_ep is None:
                self.finish(c, "NETWORK_BUSY")
                return False

        if not connect_pair(c.call_id, caller_ep, callee_ep, self.tables):
            self.finish(c, "NETWORK_BUSY")
            return False

        self.cancel(c)
        c.state = "CONNECTED"
        c.answer_ms = self.now
        return True

    def dial(self, c):
        """在 c.digits 已追加当前数字后，做号码分析并推进状态。"""
        if c is None or c.state != "COLLECTING":
            return

        result = resolve(c.digits, c.caller, self.users, self.routes)
        kind = result.get("kind")

        if kind == "INCOMPLETE":
            return

        if kind == "INVALID":
            self.finish(c, "INVALID")
            return

        if kind == "SELF_CALL":
            self.finish(c, "SELF_CALL")
            return

        if kind == "LOCAL":
            target = result.get("target")

            if (
                target not in self.users
                or target == c.caller
                or self.hooks.get(target, 0) != 0
                or target in self.waiting
            ):
                self.finish(c, "USER_BUSY")
                return

            keys = [self._user_key(c.caller), self._user_key(target)]
            if not self.pool.acquire(c.call_id, keys):
                self.finish(c, "USER_BUSY")
                return

            c.callee = target
            self.cancel(c)
            c.state = "RINGING"
            self.arm(c, "RING", RING_MS)
            return

        if kind == "TRUNK":
            group = result.get("group")
            if group != "OUT":
                self.finish(c, "NO_ROUTE")
                return

            c.callee = result.get("target", c.digits)
            selected = None
            for name in self.trunks.keys():
                keys = [self._user_key(c.caller), self._trunk_key(name)]
                if self.pool.acquire(c.call_id, keys):
                    selected = name
                    break

            if selected is None:
                self.finish(c, "NO_TRUNK")
                return

            c.trunk = selected
            self.cancel(c)
            c.state = "RINGING"
            self.arm(c, "RING", RING_MS)
            return

        self.finish(c, "INVALID")

    def handle(self, e):
        kind = e.get("kind")

        if kind == "OFFHOOK":
            user = e.get("user")
            if user not in self.hooks:
                return

            # 重复 OFFHOOK 忽略
            if self.hooks.get(user, 0) == 1:
                return

            # 先判断是否是在应答一个正在振铃的本地被叫
            ringing = self._find_ringing_call_for_callee(user)
            if ringing is not None:
                self.hooks[user] = 1
                self.answer(ringing)
                return

            # 新主叫摘机
            self.hooks[user] = 1
            self.serial += 1
            call_id = f"C{self.serial}"
            c = Call(call_id=call_id, caller=user, start_ms=self.now)
            self.calls[call_id] = c

            if not self.pool.acquire(call_id, [self._user_key(user)]):
                self.calls.pop(call_id, None)
                self.hooks[user] = 0
                return

            self.arm(c, "DIAL", DIAL_MS)
            return

        if kind == "ONHOOK":
            user = e.get("user")
            if user not in self.hooks:
                return

            # 重复 ONHOOK 且不在 waiting，直接忽略
            if self.hooks.get(user, 0) == 0 and user not in self.waiting:
                return

            self.hooks[user] = 0
            self.waiting.discard(user)

            c = self._find_active_call_for_user(user)
            if c is not None:
                if c.state == "CONNECTED":
                    self.finish(c, "NORMAL_CLEAR")
                else:
                    self.finish(c, "CALLER_CANCEL")
            return

        if kind == "DIGIT":
            user = e.get("user")
            if user not in self.hooks:
                return

            c = self._find_collecting_call(user)
            if c is None:
                return

            digit = e.get("value")
            if digit is None:
                return

            c.digits += str(digit)
            self.dial(c)
            return

        if kind == "ANSWER":
            call_id = e.get("call_id")
            c = self.calls.get(call_id)
            if c is None or c.state != "RINGING" or c.trunk is None:
                return
            self.answer(c)
            return

        if kind == "HANGUP":
            call_id = e.get("call_id")
            c = self.calls.get(call_id)
            if c is None or c.state == "ENDED" or c.trunk is None:
                return

            if c.state == "CONNECTED":
                self.finish(c, "NORMAL_CLEAR")
            else:
                self.finish(c, "CALLER_CANCEL")
            return

        if kind == "TIMEOUT":
            call_id = e.get("call_id")
            c = self.calls.get(call_id)
            if c is None or c.state == "ENDED":
                return

            token = e.get("token")
            timer_kind = e.get("value")

            # 旧 token 或类型不符的 TIMEOUT 不改变状态和资源
            if token != c.token or c.timer_kind != timer_kind:
                return

            if timer_kind == "DIAL" and c.state == "COLLECTING":
                self.finish(c, "DIAL_TIMEOUT")
            elif timer_kind == "RING" and c.state == "RINGING":
                self.finish(c, "NO_ANSWER")
            return