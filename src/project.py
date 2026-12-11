"""学生综合任务：串联号码、资源、话路、超时和话单。"""

from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair


class Project(Kernel):
    def __init__(self):
        super().__init__()
        self.call_count = 0
        self.user_to_call = {}

        # 中继时隙映射：链路1，从9开始（匹配场景PCM断言）
        trunk_list = list(self.trunks.keys()) if isinstance(self.trunks, dict) else list(self.trunks)
        self.trunk_to_ts = {t: 9 + i for i, t in enumerate(trunk_list)}

        # 中继组映射：默认OUT组对应全部中继
        self.trunk_groups = {
            "OUT": trunk_list
        }

    def _next_call_id(self):
        self.call_count += 1
        return f"C{self.call_count}"

    def _is_ts_free(self, ep):
        """检查端点对应时隙是否空闲（未被交换表占用）"""
        return ep.timeslot not in self.tables.t_maps[ep.link_id]

    def _find_call_by_event(self, e):
        """统一呼叫查找：优先call_id，其次user"""
        call_id = e.get("call_id")
        user = e.get("user")
        if call_id and call_id in self.calls:
            return self.calls[call_id]
        if user and user in self.user_to_call:
            cid = self.user_to_call[user]
            return self.calls.get(cid)
        return None

    def handle(self, e):
        kind = e["kind"]
        user = e.get("user")

        # ========== 摘机事件 ==========
        if kind == "OFFHOOK":
            # 情况1：用户正在振铃 → 摘机=应答
            if user in self.user_to_call:
                cid = self.user_to_call[user]
                if cid in self.calls:
                    c = self.calls[cid]
                    if c.state == "RINGING" and c.callee == user:
                        self.answer(c)
                        return
            # 情况2：用户已有未结束呼叫 → 重复摘机，忽略
            if user in self.user_to_call:
                cid = self.user_to_call[user]
                if cid in self.calls and self.calls[cid].state != "ENDED":
                    return
            # 情况3：主叫发起全新呼叫
            new_id = self._next_call_id()
            c = Call(call_id=new_id, caller=user, start_ms=self.now)
            self.calls[new_id] = c
            self.user_to_call[user] = new_id
            self.dial(c)
            return

        # ========== 其余事件：统一查找呼叫 ==========
        c = self._find_call_by_event(e)
        if not c:
            return

        if kind == "DIGIT":
            c.digits += e["value"]
            self.dial(c)
        elif kind == "ANSWER":
            self.answer(c)
        elif kind in ("ONHOOK", "HANGUP"):
            if user in self.waiting:
                self.waiting.remove(user)
            # 振铃阶段主叫挂机 → CALLER_CANCEL
            if c.state == "RINGING" and user == c.caller:
                reason = "CALLER_CANCEL"
            else:
                reason = "NORMAL_CLEAR"
            self.finish(c, reason=reason, trigger_user=user)
        elif kind == "TIMEOUT":
            # token校验：旧事件丢弃
            if e.get("token") != c.token:
                return
            timer_type = e["value"]
            if timer_type == "DIAL":
                self.finish(c, reason="DIAL_TIMEOUT")
            elif timer_type == "RING":
                self.finish(c, reason="NO_ANSWER")

    def dial(self, c):
        if c.state == "ENDED":
            return

        res = resolve(c.digits, c.caller, self.users, self.routes)

        if res["kind"] == "INCOMPLETE":
            c.state = "COLLECTING"
            self.arm(c, "DIAL", DIAL_MS)

        elif res["kind"] == "INVALID":
            self.finish(c, reason="INVALID")

        elif res["kind"] == "SELF_CALL":
            self.finish(c, reason="SELF_CALL")

        elif res["kind"] == "LOCAL":
            target = res["target"]
            # 振铃前即占用用户线资源（标准快照 owners 在 RINGING 阶段已有记录）
            ok = self.pool.acquire(
                c.call_id,
                [f"user:{c.caller}", f"user:{target}"]
            )
            if not ok:
                self.finish(c, reason="USER_BUSY")
                return
            c.callee = target
            c.state = "RINGING"
            self.user_to_call[target] = c.call_id
            self.cancel(c)
            self.arm(c, "RING", RING_MS)

        elif res["kind"] == "TRUNK":
            group = res.get("group", "OUT")
            group_trunks = self.trunk_groups.get(group, [])
            if not group_trunks:
                self.finish(c, reason="NO_ROUTE")
                return

            trunk = None
            for t in group_trunks:
                if f"trunk:{t}" not in self.pool.owners:
                    trunk = t
                    break
            if not trunk:
                self.finish(c, reason="NO_TRUNK")
                return

            # 中继资源立即占用（出局即占中继）
            ok = self.pool.acquire(
                c.call_id,
                [f"user:{c.caller}", f"trunk:{trunk}"]
            )
            if not ok:
                self.finish(c, reason="USER_BUSY")
                return

            c.trunk = trunk
            # 中继呼叫不记录被叫对象（外线号码只用于出局，话单被叫留空）
            c.state = "RINGING"
            self.cancel(c)
            self.arm(c, "RING", RING_MS)

    def answer(self, c):
        if c.state != "RINGING":
            return
        self.cancel(c)

        if hasattr(c, "trunk") and c.trunk:
            # 中继呼叫：中继资源已占用，直接接通话路
            ep_a = self.endpoints[c.caller]
            ep_b = Endpoint(1, self.trunk_to_ts[c.trunk])
        elif hasattr(c, "callee") and c.callee:
            # 本地呼叫：资源已在振铃前占用，这里只接通话路
            ep_a = self.endpoints[c.caller]
            ep_b = self.endpoints[c.callee]
        else:
            return

        # 时隙可用性检查（网络故障场景）
        if not self._is_ts_free(ep_a) or not self._is_ts_free(ep_b):
            self.pool.release(c.call_id)
            self.finish(c, reason="NETWORK_BUSY")
            return

        # 接通话路
        try:
            connect_pair(c.call_id, ep_a, ep_b, self.tables)
        except Exception:
            self.pool.release(c.call_id)
            self.finish(c, reason="NETWORK_BUSY")
            return

        # 接通成功才更新状态
        c.state = "CONNECTED"
        c.answer_ms = self.now

    def finish(self, c, reason, trigger_user=None):
        if c.state == "ENDED":
            return

        if c.state == "CONNECTED":
            disconnect_pair(c.call_id, self.tables)

        c.end_ms = self.now
        c.reason = reason
        c.state = "ENDED"

        self.pool.release(c.call_id)
        self.records.append(make_record(c))

        # 清理用户映射
        if c.caller in self.user_to_call:
            if trigger_user == c.caller:
                del self.user_to_call[c.caller]
        if hasattr(c, "callee") and c.callee:
            if c.callee in self.users and c.callee in self.user_to_call:
                if trigger_user == c.callee:
                    del self.user_to_call[c.callee]
                elif trigger_user == c.caller:
                    self.waiting.add(c.callee)
