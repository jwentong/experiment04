"""学生综合任务：串联号码、资源、话路、超时和话单。"""

from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):

    def _active_call_for_user(self, user):
        """查找与本地用户相关的未结束呼叫。"""
        for call in self.calls.values():
            if call.state == "ENDED":
                continue

            if call.caller == user:
                return call

            if call.trunk is None and call.callee == user:
                return call

        return None

    def _ringing_local_call_for_user(self, user):
        """查找正在呼叫该本地被叫的振铃呼叫。"""
        for call in self.calls.values():
            if (
                call.state == "RINGING"
                and call.trunk is None
                and call.callee == user
            ):
                return call

        return None

    def finish(self, call, reason):
        """幂等结束呼叫，释放话路和资源并生成一条话单。"""
        if call.state == "ENDED":
            return False

        disconnect_pair(call.call_id, self.tables)
        self.pool.release(call.call_id)
        self.cancel(call)

        call.state = "ENDED"
        call.end_ms = self.now
        call.reason = reason

        local_users = [call.caller]

        if call.trunk is None and call.callee in self.hooks:
            local_users.append(call.callee)

        # 呼叫结束后，仍然摘机的本地用户必须先真实挂机。
        for user in local_users:
            if self.hooks[user] == 1:
                self.waiting.add(user)

        self.records.append(make_record(call))
        return True

    def answer(self, call):
        """为振铃呼叫建立双向话路。"""
        if call.state != "RINGING":
            return False

        caller_endpoint = self.endpoints[call.caller]

        if call.trunk is None:
            peer_endpoint = self.endpoints[call.callee]
        else:
            peer_endpoint = Endpoint(
                *self.trunks[call.trunk]
            )

        connected = connect_pair(
            call.call_id,
            caller_endpoint,
            peer_endpoint,
            self.tables,
        )

        if not connected:
            self.finish(call, "NETWORK_BUSY")
            return False

        self.cancel(call)
        call.state = "CONNECTED"
        call.answer_ms = self.now
        return True

    def dial(self, call):
        """分析累计号码并进入振铃或结束呼叫。"""
        if call.state != "COLLECTING":
            return

        result = resolve(
            call.digits,
            call.caller,
            self.users,
            self.routes,
        )
        kind = result["kind"]

        if kind == "INCOMPLETE":
            return

        if kind in ("INVALID", "SELF_CALL"):
            self.finish(call, kind)
            return

        call.callee = result["target"]

        if kind == "LOCAL":
            target = result["target"]

            target_unavailable = (
                self.hooks[target] != 0
                or target in self.waiting
            )

            if target_unavailable:
                self.finish(call, "USER_BUSY")
                return

            acquired = self.pool.acquire(
                call.call_id,
                [f"user:{target}"],
            )

            if not acquired:
                self.finish(call, "USER_BUSY")
                return

        elif kind == "TRUNK":
            if result["group"] != "OUT":
                self.finish(call, "NO_ROUTE")
                return

            selected_trunk = None

            # 按配置顺序选择第一条可用中继。
            for trunk in self.trunks:
                acquired = self.pool.acquire(
                    call.call_id,
                    [f"trunk:{trunk}"],
                )

                if acquired:
                    selected_trunk = trunk
                    break

            if selected_trunk is None:
                self.finish(call, "NO_TRUNK")
                return

            call.trunk = selected_trunk

        # 收号完成后取消DIAL计时器，再启动RING计时器。
        self.cancel(call)
        call.state = "RINGING"
        self.arm(call, "RING", RING_MS)

    def handle(self, event):
        """处理一个用户、外线或计时器事件。"""
        kind = event["kind"]

        if kind == "OFFHOOK":
            user = event["user"]

            # 重复摘机采样不得重复创建或应答。
            if self.hooks[user] == 1:
                return

            self.hooks[user] = 1

            # 本地被叫摘机时应答已有振铃呼叫。
            ringing_call = self._ringing_local_call_for_user(
                user
            )

            if ringing_call is not None:
                self.answer(ringing_call)
                return

            # 等待真实挂机或资源已被占用时，不能创建新呼叫。
            if (
                user in self.waiting
                or f"user:{user}" in self.pool.owners
            ):
                return

            call_id = f"C{self.serial + 1}"

            acquired = self.pool.acquire(
                call_id,
                [f"user:{user}"],
            )

            if not acquired:
                return

            self.serial += 1

            call = Call(
                call_id,
                user,
                self.now,
            )
            self.calls[call_id] = call
            self.arm(call, "DIAL", DIAL_MS)
            return

        if kind == "ONHOOK":
            user = event["user"]

            # 重复挂机采样不产生任何额外动作。
            if self.hooks[user] == 0:
                return

            self.hooks[user] = 0
            self.waiting.discard(user)

            call = self._active_call_for_user(user)

            if call is not None:
                if call.state == "CONNECTED":
                    reason = "NORMAL_CLEAR"
                else:
                    reason = "CALLER_CANCEL"

                self.finish(call, reason)

            return

        if kind == "DIGIT":
            user = event["user"]

            call = next(
                (
                    current_call
                    for current_call in self.calls.values()
                    if current_call.caller == user
                    and current_call.state == "COLLECTING"
                ),
                None,
            )

            # 非主叫或非收号状态下的数字事件直接忽略。
            if call is None:
                return

            call.digits += event["value"]
            self.dial(call)
            return

        if kind in ("ANSWER", "HANGUP", "TIMEOUT"):
            call = self.calls.get(event["call_id"])

            if call is None or call.state == "ENDED":
                return

            if kind == "ANSWER":
                # ANSWER只用于模拟外线；本地被叫通过OFFHOOK应答。
                if (
                    call.trunk is not None
                    and call.state == "RINGING"
                ):
                    self.answer(call)

                return

            if kind == "HANGUP":
                # HANGUP只用于模拟外线。
                if call.trunk is None:
                    return

                if call.state == "CONNECTED":
                    reason = "NORMAL_CLEAR"
                else:
                    reason = "CALLER_CANCEL"

                self.finish(call, reason)
                return

            # token或类型不匹配说明这是已经失效的旧计时器事件。
            if (
                event["token"] != call.token
                or event["value"] != call.timer_kind
            ):
                return

            if (
                call.state == "COLLECTING"
                and event["value"] == "DIAL"
            ):
                self.finish(call, "DIAL_TIMEOUT")

            elif (
                call.state == "RINGING"
                and event["value"] == "RING"
            ):
                self.finish(call, "NO_ANSWER")

            return
        