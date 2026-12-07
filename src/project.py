"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        if c.state == "ENDED": return
        if c.state == "CONNECTED":
            try: disconnect_pair(c.call_id, self.tables)
            except Exception: pass
        self.pool.release(c.call_id)
        self.cancel(c)
        c.state = "ENDED"
        c.reason = reason
        c.end_ms = self.now
        self.records.append(make_record(c))
        
        if c.caller in self.hooks and self.hooks[c.caller] == 1:
            self.waiting.add(c.caller)
        if c.callee in self.hooks and self.hooks.get(c.callee) == 1:
            self.waiting.add(c.callee)

    def answer(self, c):
        self.cancel(c)
        a = self.endpoints[c.caller]
        if c.trunk:
            trunk_ts = {"T1": 9, "T2": 10}
            b = Endpoint(1, trunk_ts.get(c.trunk, 9))
        else:
            b = self.endpoints[c.callee]
            
        try:
            if connect_pair(c.call_id, a, b, self.tables):
                c.state = "CONNECTED"
                c.answer_ms = self.now
            else:
                self.finish(c, "NETWORK_BUSY")
        except Exception:
            self.finish(c, "NETWORK_BUSY")

    def dial(self, c):
        res = resolve(c.digits, c.caller, self.users, self.routes)
        kind = res["kind"]
        
        if kind == "INCOMPLETE": return
        if kind in ("INVALID", "SELF_CALL"):
            self.finish(c, kind)
            return
            
        if kind == "LOCAL":
            callee = res["target"]
            if self.hooks.get(callee) == 1 or callee in self.waiting:
                self.finish(c, "USER_BUSY")
                return
            if not self.pool.acquire(c.call_id, [f"user:{callee}"]):
                self.finish(c, "USER_BUSY")
                return
                
            c.callee = callee
            c.state = "RINGING"
            self.cancel(c)
            self.arm(c, "RING", RING_MS)
            
        elif kind == "TRUNK":
            if res.get("group") != "OUT":
                self.finish(c, "NO_ROUTE")
                return
            trunk_id = None
            for t in self.trunks:
                if self.pool.acquire(c.call_id, [f"trunk:{t}"]):
                    trunk_id = t
                    break
            if not trunk_id:
                self.finish(c, "NO_TRUNK")
                return
                
            c.trunk = trunk_id
            c.callee = c.digits
            c.state = "RINGING"
            self.cancel(c)
            self.arm(c, "RING", RING_MS)

    def handle(self, e):
        kind = e["kind"]
        user = e.get("user")
        call_id = e.get("call_id")
        
        if kind == "OFFHOOK":
            for c in self.calls.values():
                if c.callee == user and c.state == "RINGING":
                    self.hooks[user] = 1
                    self.answer(c)
                    return
            
            if user in self.waiting: return
            for c in self.calls.values():
                if c.state != "ENDED" and (c.caller == user or c.callee == user):
                    return
                    
            self.hooks[user] = 1
            self.serial += 1
            c = Call(call_id=f"C{self.serial}", caller=user, start_ms=self.now)
            self.calls[c.call_id] = c
            self.pool.acquire(c.call_id, [f"user:{user}"])
            self.arm(c, "DIAL", DIAL_MS)
            
        elif kind == "DIGIT":
            for c in self.calls.values():
                if c.caller == user and c.state == "COLLECTING":
                    c.digits += e["value"]
                    self.dial(c)
                    break
                    
        elif kind == "ONHOOK":
            self.hooks[user] = 0
            self.waiting.discard(user)
            for c in self.calls.values():
                if (c.caller == user or c.callee == user) and c.state != "ENDED":
                    reason = "NORMAL_CLEAR" if c.state == "CONNECTED" else "CALLER_CANCEL"
                    self.finish(c, reason)
                    break
                    
        elif kind == "ANSWER":
            c = self.calls.get(call_id)
            if c and c.state == "RINGING": self.answer(c)
                
        elif kind == "HANGUP":
            c = self.calls.get(call_id)
            if c and c.state != "ENDED":
                reason = "NORMAL_CLEAR" if c.state == "CONNECTED" else "CALLER_CANCEL"
                self.finish(c, reason)
                
        elif kind == "TIMEOUT":
            c = self.calls.get(call_id)
            if c and c.token == e.get("token") and c.timer_kind == e.get("value"):
                if c.timer_kind == "DIAL" and c.state == "COLLECTING":
                    self.finish(c, "DIAL_TIMEOUT")
                elif c.timer_kind == "RING" and c.state == "RINGING":
                    self.finish(c, "NO_ANSWER")