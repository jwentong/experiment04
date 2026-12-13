# -*- coding: utf-8 -*-
"""Project：整机业务（实验四，20 分）。

事件  ->  号码分析  ->  资源申请  ->  T/S 交换  ->  话单
"""

from .config import TRUNKS
from .kernel import Call, Kernel
from .records import make_record
from .resources import ResourcePool, trunk_key, user_key
from .routing import resolve
from .switch_connections import connect_pair, disconnect_pair
from .switch_models import Endpoint

COLLECTING = "COLLECTING"
RINGING = "RINGING"
CONNECTED = "CONNECTED"
ENDED = "ENDED"

DIAL_MS = 5000          # 从摘机起的总收号时限，输数字不重置
RING_MS = 10000         # 从开始振铃起

TRUNK_ORDER = ("T1", "T2")
OUT_GROUP = "OUT"

# 2) 结束原因字符串：必须与 scenarios.py / grading 的期望值完全一致
REASONS = {
    "cancel": "CALLER_CANCEL",
    "clear": "NORMAL_CLEAR",
    "dial_timeout": "DIAL_TIMEOUT",
    "no_answer": "NO_ANSWER",
    "no_trunk": "NO_TRUNK",
    "no_route": "NO_ROUTE",
    "busy": "USER_BUSY",
    "self_call": "SELF_CALL",
    "invalid": "INVALID",
    "network_busy": "NETWORK_BUSY",
}

LOCAL_EXCLUDED = set(TRUNK_ORDER)   # 外线模拟端点，不是本地分机
# ================================================================


def _field(obj, *names, default=None):
    for name in names:
        if isinstance(obj, dict):
            if name in obj:
                return obj[name]
        elif hasattr(obj, name):
            return getattr(obj, name)
    return default


class Project(Kernel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pool = ResourcePool()
        self.calls = {}         # call_id -> Call
        self.records = []       # 已结束话单
        self.waiting = set()    # 呼叫已结束但仍摘机的本地用户
        self._seq = 0

    # ---------------- 框架适配层 ----------------
    def _now(self):
        """当前逻辑时间（毫秒），由 Kernel.run 推进。"""
        return self.now

    def _new_call(self, **fields):
        return Call(**fields)

    def _arm(self, call, timer_kind, delay_ms):
        self.arm(call, timer_kind, delay_ms)

    def _cancel(self, call):
        self.cancel(call)

    def _endpoint_of(self, user, trunk=None):
        if trunk:
            return Endpoint(*TRUNKS[trunk])
        return self.endpoints[str(user)]

    def _connect(self, call):
        """接通双向话路；同链路不同时隙也须由 connect_pair 检查 T/S 冲突。"""
        return connect_pair(
            call.call_id,
            self._endpoint_of(call.caller),
            self._endpoint_of(call.callee, call.trunk),
            self.tables,
        )

    def _disconnect(self, call):
        disconnect_pair(call.call_id, self.tables)

    def _users(self):
        return getattr(self, "users", getattr(getattr(self, "config", None), "users", {}))

    def _routes(self):
        return getattr(self, "routes", getattr(getattr(self, "config", None), "routes", []))

    # ---------------- 事件入口 ----------------
    def handle(self, event):
        kind = str(_field(event, "type", "kind", "event", default="")).upper()
        if kind == "OFFHOOK":
            self._on_offhook(_field(event, "user", "caller", "number"))
        elif kind == "ONHOOK":
            self._on_onhook(_field(event, "user", "caller", "number"))
        elif kind == "DIGIT":
            self._on_digit(_field(event, "call_id", "call"),
                           _field(event, "user"),
                           _field(event, "value", "digit"))
        elif kind == "ANSWER":
            self._on_answer(_field(event, "call_id", "call"))
        elif kind == "HANGUP":
            self._on_hangup(_field(event, "call_id", "call"))
        elif kind == "TIMEOUT":
            self._on_timeout(
                _field(event, "call_id", "call"),
                _field(event, "token"),
                _field(event, "value", "timer_kind"),
            )

    # ---------------- 摘机 / 挂机 ----------------
    def _on_offhook(self, user):
        if not user:
            return
        user = str(user)

        # 本地被叫摘机 = 应答
        ringing = self._ringing_for(user)
        if ringing is not None:
            self._answer(ringing)
            return

        if user in LOCAL_EXCLUDED:
            return
        if user in self.waiting:            # 未真实挂机前不能再次使用
            return
        if self.pool.owner_of(user_key(user)) is not None:   # 重复摘机
            return

        call_id = self._next_call_id()
        if not self.pool.acquire(call_id, [user_key(user)]):
            return
        call = self._new_call(
            call_id=call_id, caller=user, start_ms=self._now(), digits="",
            callee=None, state=COLLECTING, token=0, timer_kind=None,
            answer_ms=None, end_ms=None, reason=None, trunk=None,
        )
        self.calls[call_id] = call
        self._arm(call, "DIAL", DIAL_MS)

    def _on_onhook(self, user):
        if not user:
            return
        user = str(user)

        if user in self.waiting:
            self.waiting.discard(user)
            return

        call = self._call_of_user(user)
        if call is None:
            return
        if call.state == CONNECTED:
            self.finish(call, REASONS["clear"], released_user=user)
        else:
            self.finish(call, REASONS["cancel"], released_user=user)

    # ---------------- 收号 ----------------
    def _on_digit(self, call_id, user, digit):
        if call_id:
            call = self.calls.get(call_id)
        else:
            call = self._collecting_of(user)      # 界面/场景的数字只带分机号
        if call is None or call.state != COLLECTING:
            return
        digit = "" if digit is None else str(digit)
        if len(digit) != 1 or digit not in "0123456789":
            return

        call.digits += digit
        result = resolve(call.digits, call.caller, self._users(), self._routes())
        kind = result.get("kind")

        if kind == "LOCAL":
            self._route_local(call, result["target"])
        elif kind == "TRUNK":
            self._route_trunk(call, result)
        elif kind == "SELF_CALL":
            self.finish(call, REASONS["self_call"])
        elif kind == "INVALID":
            self.finish(call, REASONS["invalid"])
        # INCOMPLETE：继续收号，计时不重置

    def _route_local(self, call, target):
        target = str(target)
        if target in self.waiting:
            self.finish(call, REASONS["busy"])
            return
        if self.pool.owner_of(user_key(target)) is not None:
            self.finish(call, REASONS["busy"])
            return
        if not self.pool.acquire(call.call_id, [user_key(target)]):
            self.finish(call, REASONS["busy"])
            return

        call.callee = target
        self._cancel(call)
        call.state = RINGING
        self._arm(call, "RING", RING_MS)

    def _route_trunk(self, call, result):
        if result.get("group") != OUT_GROUP:
            self.finish(call, REASONS["no_route"])
            return

        trunk = self._pick_trunk(call.call_id)
        if trunk is None:
            self.finish(call, REASONS["no_trunk"])
            return

        call.trunk = trunk
        call.callee = result.get("target")
        self._cancel(call)
        call.state = RINGING
        self._arm(call, "RING", RING_MS)

    def _pick_trunk(self, call_id):
        for trunk in TRUNK_ORDER:                       # 振铃阶段即占用
            if self.pool.acquire(call_id, [trunk_key(trunk)]):
                return trunk
        return None

    # ---------------- 应答 ----------------
    def _on_answer(self, call_id):
        call = self.calls.get(call_id) if call_id else None
        if call is None or call.state != RINGING:
            return
        if call.trunk is None:                          # ANSWER 仅对外线生效
            return
        self._answer(call)

    def _answer(self, call):
        if call.state != RINGING:
            return
        if not self._connect(call):
            self.finish(call, REASONS["network_busy"])
            return
        call.state = CONNECTED
        call.answer_ms = self._now()
        self._cancel(call)

    def _on_hangup(self, call_id):
        call = self.calls.get(call_id) if call_id else None
        if call is None or call.trunk is None:          # HANGUP 仅对外线生效
            return
        if call.state == CONNECTED:
            self.finish(call, REASONS["clear"])
        else:
            self.finish(call, REASONS["cancel"])

    # ---------------- 定时器 ----------------
    def _on_timeout(self, call_id, token, timer_kind):
        call = self.calls.get(call_id) if call_id else None
        if call is None or call.state == ENDED:
            return None
        if token != call.token or timer_kind != call.timer_kind:   # 旧 token 直接丢弃
            return None
        if call.state == COLLECTING:
            self.finish(call, REASONS["dial_timeout"])
        elif call.state == RINGING:
            self.finish(call, REASONS["no_answer"])
        return None

    # ---------------- 结束（幂等） ----------------
    def finish(self, call, reason, released_user=None):
        if call.state == ENDED:
            return
        if call.state == CONNECTED:
            self._disconnect(call)

        self._cancel(call)
        call.end_ms = self._now()
        call.reason = reason
        call.state = ENDED

        self.pool.release(call.call_id)                 # 释放全部归属
        self.records.append(make_record(call))

        # 仍摘机的本地用户进入 waiting；不强行修改对端 hooks
        for user in (call.caller, call.callee):
            if not user or str(user) in LOCAL_EXCLUDED:
                continue
            if str(user) == str(released_user):
                continue
            if user == call.caller or call.answer_ms is not None:
                self.waiting.add(str(user))

    # ---------------- 查询辅助 ----------------
    def _next_call_id(self):
        while True:
            self._seq += 1
            call_id = "C%d" % self._seq
            if call_id not in self.calls:
                return call_id

    def _call_of_user(self, user):
        for call in self.calls.values():
            if call.state == ENDED:
                continue
            if str(call.caller) == str(user) or str(call.callee) == str(user):
                return call
        return None

    def _collecting_of(self, user):
        if not user:
            return None
        for call in self.calls.values():
            if call.state == COLLECTING and str(call.caller) == str(user):
                return call
        return None

    def _ringing_for(self, user):
        for call in self.calls.values():
            if call.state == RINGING and str(call.callee) == str(user):
                return call
        return None

    def active_calls(self):
        return [c for c in self.calls.values() if c.state != ENDED]

    def snapshot_records(self):
        return list(self.records)

    def summary(self):
        from .records import summarize
        return summarize(list(self.calls.values()), self.records, self.pool.owners)