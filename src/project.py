"""学生综合任务：串联号码、资源、话路、超时和话单。"""
from src.kernel import Kernel, Call
from src.config import DIAL_MS, RING_MS
from src.routing import resolve
from src.records import make_record
from src.switch_models import Endpoint
from src.switch_connections import connect_pair, disconnect_pair

class Project(Kernel):

    def finish(self, c, reason):
        # 重复调用保护
        if c.state == 'ENDED':
            return
            
        was_connected = (c.state == 'CONNECTED')
        
        c.state = 'ENDED'
        c.end_ms = self.now
        c.reason = reason
        self.cancel(c)
        
        # 如果曾经接通，释放双向话路
        if was_connected:
            disconnect_pair(c.call_id, self.tables)
            
        # 释放所有归属资源（用户和可能的中继）
        self.pool.release(c.call_id)
        
        # 仍摘机的本地用户进入 waiting（不强行改 hooks）
        if c.callee and not c.trunk and self.hooks.get(c.callee) == 1:
            self.waiting.add(c.callee)
        if c.caller and self.hooks.get(c.caller) == 1:
            self.waiting.add(c.caller)
            
        # 写话单
        self.records.append(make_record(c))

    def answer(self, c):
        if c.state != 'RINGING':
            return
            
        self.cancel(c)
        
        # 获取主叫端点和被叫端点
        ep_a = self.endpoints[c.caller]
        if c.trunk:
            ep_b = Endpoint(self.trunks[c.trunk][0], self.trunks[c.trunk][1])
        else:
            ep_b = self.endpoints[c.callee]
            
        # 尝试接续话路
        if connect_pair(c.call_id, ep_a, ep_b, self.tables):
            c.state = 'CONNECTED'
            c.answer_ms = self.now
        else:
            self.finish(c, 'NETWORK_BUSY')

    def dial(self, c):
        res = resolve(c.digits, c.caller, self.users, self.routes)
        
        if res['kind'] == 'INCOMPLETE':
            return
            
        if res['kind'] in ('INVALID', 'SELF_CALL'):
            self.finish(c, res['kind'])
            return
            
        if res['kind'] == 'LOCAL':
            target = res['target']
            # 检查被叫状态（被叫已摘机或处于等待挂机状态，均为 USER_BUSY）
            if self.hooks.get(target) == 1 or target in self.waiting:
                self.finish(c, 'USER_BUSY')
                return
                
            if self.pool.acquire(c.call_id, [f'user:{target}']):
                c.callee = target
                c.state = 'RINGING'
                self.cancel(c)
                self.arm(c, 'RING', RING_MS)
            else:
                self.finish(c, 'USER_BUSY')
            return
            
        if res['kind'] == 'TRUNK':
            if res['group'] != 'OUT':
                self.finish(c, 'NO_ROUTE')
                return
                
            allocated = False
            # 按 T1, T2 顺序选择首个可用中继
            for t in self.trunks:
                if self.pool.acquire(c.call_id, [f'trunk:{t}']):
                    c.trunk = t
                    c.callee = c.digits
                    c.state = 'RINGING'
                    self.cancel(c)
                    self.arm(c, 'RING', RING_MS)
                    allocated = True
                    break
                    
            if not allocated:
                self.finish(c, 'NO_TRUNK')

    def handle(self, e):
        kind = e.get('kind')
        user = e.get('user')
        value = e.get('value')
        call_id = e.get('call_id')
        token = e.get('token')
        
        if kind == 'OFFHOOK':
            if user not in self.users: return
            if self.hooks.get(user) == 1: return
            self.hooks[user] = 1
            
            if user in self.waiting:
                return
                
            # 查找是否有正打向自己的呼叫（本地被叫接听）
            for c in self.calls.values():
                if c.state == 'RINGING' and c.callee == user and not c.trunk:
                    self.answer(c)
                    return
                    
            # 作为主叫发起呼叫（修复：先自增，让首个呼叫为 C1）
            self.serial += 1
            cid = f'C{self.serial}'
            c = Call(call_id=cid, caller=user, start_ms=self.now, state='COLLECTING')
            self.pool.acquire(cid, [f'user:{user}'])
            self.calls[cid] = c
            self.arm(c, 'DIAL', DIAL_MS)
            return
            
        if kind == 'ONHOOK':
            if user not in self.users: return
            self.hooks[user] = 0
            if user in self.waiting:
                self.waiting.remove(user)
                
            for c in list(self.calls.values()):
                if c.state == 'ENDED': continue
                if c.caller == user:
                    reason = 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL'
                    self.finish(c, reason)
                elif c.callee == user and not c.trunk and c.state == 'CONNECTED':
                    self.finish(c, 'NORMAL_CLEAR')
            return
            
        if kind == 'DIGIT':
            for c in self.calls.values():
                if c.caller == user and c.state == 'COLLECTING':
                    c.digits += value
                    self.dial(c)
                    break
            return
            
        if kind == 'ANSWER':
            c = self.calls.get(call_id)
            if c and c.state == 'RINGING':
                self.answer(c)
            return
            
        if kind == 'HANGUP':
            c = self.calls.get(call_id)
            if c and c.state != 'ENDED':
                reason = 'NORMAL_CLEAR' if c.state == 'CONNECTED' else 'CALLER_CANCEL'
                self.finish(c, reason)
            return
            
        if kind == 'TIMEOUT':
            c = self.calls.get(call_id)
            if not c: return
            # 旧 token 或类型不符 TIMEOUT，保持状态及资源不变
            if c.token == token and c.timer_kind == value:
                if value == 'DIAL':
                    self.finish(c, 'DIAL_TIMEOUT')
                elif value == 'RING':
                    self.finish(c, 'NO_ANSWER')
            return