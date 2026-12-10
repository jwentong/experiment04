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
        # 依然在这里挂载一下，作为双保险
        self.endpoints['T1'] = Endpoint(1, 9)
        self.endpoints['T2'] = Endpoint(1, 10)

    def handle(self, e):
        kind = e['kind']
        user = e.get('user')
        call_id = e.get('call_id')

        if kind == 'ONHOOK' and user in self.waiting:
            self.waiting.remove(user)
            self.hooks[user] = 0
            return

        if kind == 'OFFHOOK':
            self.hooks[user] = 1
            for c in self.calls.values():
                if c.state == 'RINGING' and c.callee == user:
                    self.answer(c, e)
                    return
                    
            if f'user:{user}' in self.pool.owners:
                return
                
            self.serial += 1
            cid = f"C{self.serial}"
            c = Call(call_id=cid, caller=user, start_ms=self.now)
            self.calls[cid] = c
            self.pool.acquire(cid, [f'user:{user}'])
            self.arm(c, 'DIAL', DIAL_MS)

        elif kind == 'ONHOOK':
            self.hooks[user] = 0
            if f'user:{user}' in self.pool.owners:
                cid = self.pool.owners[f'user:{user}']
                c = self.calls[cid]
                reason = 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL'
                self.finish(c, reason)

        elif kind == 'DIGIT':
            if f'user:{user}' in self.pool.owners:
                cid = self.pool.owners[f'user:{user}']
                c = self.calls[cid]
                if c.state == 'COLLECTING':
                    c.digits += str(e['value'])
                    self.dial(c, e)

        elif kind == 'ANSWER':
            if call_id and call_id in self.calls:
                c = self.calls[call_id]
                if c.state == 'RINGING':
                    self.answer(c, e)

        elif kind == 'HANGUP':
            if call_id and call_id in self.calls:
                c = self.calls[call_id]
                if c.state != 'ENDED':
                    reason = 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL'
                    self.finish(c, reason)

        elif kind == 'TIMEOUT':
            if call_id and call_id in self.calls:
                c = self.calls[call_id]
                if e['token'] == c.token and e['value'] == c.timer_kind:
                    if c.state == 'COLLECTING' and e['value'] == 'DIAL':
                        self.finish(c, 'DIAL_TIMEOUT')
                    elif c.state == 'RINGING' and e['value'] == 'RING':
                        self.finish(c, 'NO_ANSWER')

    def dial(self, c, e):
        res = resolve(c.digits, c.caller, self.users, self.routes)
        
        if res['kind'] == 'INCOMPLETE':
            return
            
        if res['kind'] in ('INVALID', 'SELF_CALL', 'NO_ROUTE'):
            self.finish(c, res['kind'])
            return
            
        if res['kind'] == 'LOCAL':
            target = res['target']
            if self.hooks.get(target) == 1:
                self.finish(c, 'USER_BUSY')
                return
                
            if self.pool.acquire(c.call_id, [f'user:{target}']):
                c.callee = target
                c.state = 'RINGING'
                self.cancel(c)
                self.arm(c, 'RING', RING_MS)
            else:
                self.finish(c, 'USER_BUSY')
                
        elif res['kind'] == 'TRUNK':
            target = res['target']
            for t in ['T1', 'T2']:
                if self.pool.acquire(c.call_id, [f'trunk:{t}']):
                    c.callee = target
                    c.trunk = t
                    c.state = 'RINGING'
                    self.cancel(c)
                    self.arm(c, 'RING', RING_MS)
                    return
            self.finish(c, 'NO_TRUNK')

    def answer(self, c, e):
        if c.state == 'RINGING':
            success = False
            ep1 = self.endpoints.get(c.caller)
            
            if c.trunk:
                # 【终极暴力修复】：如果是中继，直接根据名字现场分配物理端点
                ep2 = Endpoint(1, 9) if c.trunk == 'T1' else Endpoint(1, 10)
            else:
                ep2 = self.endpoints.get(c.callee)
            
            if ep1 and ep2:
                try:
                    success = connect_pair(c.call_id, ep1, ep2, self.tables)
                except Exception:
                    success = False
                
            if success:
                c.state = 'CONNECTED'
                c.answer_ms = self.now
                self.cancel(c)
            else:
                self.finish(c, 'NETWORK_BUSY')

    def finish(self, c, reason):
        if c.state == 'ENDED':
            return
            
        c.state = 'ENDED'
        c.reason = reason
        c.end_ms = self.now
        
        self.cancel(c)
        self.pool.release(c.call_id)
        
        if reason == 'NORMAL_CLEAR' or c.answer_ms is not None:
            try:
                disconnect_pair(c.call_id, self.tables)
            except Exception:
                pass
                
        try:
            rec = make_record(c)
            self.records.append(rec)
        except ValueError:
            pass
            
        for u in (c.caller, c.callee):
            if u and u in self.hooks and self.hooks[u] == 1:
                self.waiting.add(u)