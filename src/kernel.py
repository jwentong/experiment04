"""提供确定性的事件队列、时钟与调用日志；业务策略由Project实现。"""
from dataclasses import dataclass,asdict
import heapq,itertools
from src.config import USERS,TRUNKS,ROUTES
from src.switch_models import Tables,Endpoint,snapshot
from src.resources import ResourcePool
from src.records import summarize

@dataclass
class Call:
    call_id:str
    caller:str
    start_ms:int
    digits:str=''
    callee:str|None=None
    state:str='COLLECTING'
    token:int=0
    timer_kind:str|None=None
    answer_ms:int|None=None
    end_ms:int|None=None
    reason:str=''
    trunk:str|None=None

class Kernel:
    def __init__(self):
        self.users=list(USERS);self.routes=[dict(r) for r in ROUTES]
        self.trunks=dict(TRUNKS);self.hooks=dict.fromkeys(self.users,0);self.waiting=set()
        self.pool=ResourcePool();self.calls={};self.tables=Tables();self.records=[];self.logs=[]
        self.now=0;self.serial=0;self.queue=[];self.sequence=itertools.count()
        self.endpoints={u:Endpoint(0,i+1) for i,u in enumerate(self.users)}
    def enqueue(self,time_ms,kind,user=None,value=None,call_id=None,token=None):
        if not isinstance(time_ms,int) or time_ms<self.now:raise ValueError('时间必须是非倒退的整数毫秒')
        if kind not in ['OFFHOOK','ONHOOK','DIGIT','ANSWER','HANGUP','TIMEOUT']:raise ValueError('未知事件')
        if kind in ['OFFHOOK','ONHOOK','DIGIT'] and user not in self.users:raise ValueError('未知分机')
        if kind=='DIGIT' and (not isinstance(value,str) or len(value)!=1):raise ValueError('DIGIT为一个字符')
        heapq.heappush(self.queue,(time_ms,next(self.sequence),dict(kind=kind,user=user,value=value,call_id=call_id,token=token)))
    def arm(self,c,kind,delay):
        c.token+=1;c.timer_kind=kind
        self.enqueue(self.now+delay,'TIMEOUT',value=kind,call_id=c.call_id,token=c.token)
    def cancel(self,c):c.token+=1;c.timer_kind=None
    def run(self,until=None):
        if until is not None and until<self.now:raise ValueError('时间不能倒退')
        while self.queue and (until is None or self.queue[0][0]<=until):
            self.now,_,event=heapq.heappop(self.queue);self.handle(event)
            self.logs.append({'time_ms':self.now,'event':event,**self.snapshot()})
        if until is not None:self.now=until
        return self
    def snapshot(self):
        return {'calls':[asdict(c) for c in self.calls.values()],'hooks':dict(self.hooks),
            'waiting':sorted(self.waiting),'owners':dict(self.pool.owners),'tables':snapshot(self.tables),
            'records':list(self.records),'stats':summarize(list(self.calls.values()),self.records,self.pool.owners)}
