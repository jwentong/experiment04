"""确定性场景同时供课堂演示和整机验证使用。"""
from src.project import Project
from src.switch_engine import sample_frame,exchange_frame
from src.switch_models import IDLE

def dial(s,u,number,start=0):
    s.enqueue(start,'OFFHOOK',u)
    for i,digit in enumerate(number,1):s.enqueue(start+i*100,'DIGIT',u,digit)

def connected(external=False):
    s=Project();dial(s,'1001','9001' if external else '1002')
    s.enqueue(800,'ANSWER',call_id='C1') if external else s.enqueue(800,'OFFHOOK','1002')
    return s.run(800)

def scenario(name):
    s=Project()
    if name in ['local_pcm','local_release','peer_release','duplicate_release','wait_onhook','stale_timer']:
        s=connected();c=s.calls['C1']
        if name=='local_pcm':
            f=sample_frame();o=exchange_frame(f,s.tables)
            ok=int(o[0,1])==int(f[0,2]) and int(o[0,2])==int(f[0,1])
        elif name=='stale_timer':s.run(10400);ok=c.state=='CONNECTED' and len(s.tables.pairs)==1
        else:
            s.enqueue(1200,'ONHOOK','1002' if name=='peer_release' else '1001');s.run(1200)
            if name=='duplicate_release':s.finish(c,'NORMAL_CLEAR');s.finish(c,'NORMAL_CLEAR')
            ok=not s.pool.owners and not s.tables.pairs and len(s.records)==1 and s.records[0]['duration_ms']==400
            if name=='wait_onhook':
                ok=ok and '1002' in s.waiting;s.enqueue(1300,'ONHOOK','1002');s.run(1300);ok=ok and '1002' not in s.waiting
    elif name=='concurrent_local':
        dial(s,'1001','1002');dial(s,'1003','1004')
        s.enqueue(800,'OFFHOOK','1002');s.enqueue(800,'OFFHOOK','1004');s.run(800)
        f=sample_frame();o=exchange_frame(f,s.tables)
        ok=len(s.tables.pairs)==2 and all(o[0,a]==f[0,b] for a,b in [(1,2),(2,1),(3,4),(4,3)])
    elif name=='busy_preserves':
        s=connected();dial(s,'1003','1002',900);s.run(1400)
        ok=s.calls['C2'].reason=='USER_BUSY' and s.calls['C1'].state=='CONNECTED' and len(s.tables.pairs)==1
    elif name in ['trunk_pcm','trunk_release','trunk_reuse']:
        s=connected(True);f=sample_frame();o=exchange_frame(f,s.tables)
        ok=o[0,1]==f[1,9] and o[1,9]==f[0,1]
        if name!='trunk_pcm':
            s.enqueue(1200,'HANGUP',call_id='C1');s.run(1200)
            ok=ok and not s.pool.owners and not s.tables.pairs
        if name=='trunk_reuse':
            dial(s,'1003','9002',1300);s.enqueue(2100,'ANSWER',call_id='C2');s.run(2100)
            ok=ok and s.calls['C2'].trunk=='T1' and s.calls['C2'].state=='CONNECTED'
    elif name=='trunk_exhaustion':
        for u,n in [('1001','9001'),('1002','9002'),('1003','9003')]:dial(s,u,n)
        s.enqueue(800,'ANSWER',call_id='C1');s.enqueue(800,'ANSWER',call_id='C2');s.run(800)
        ok=s.calls['C3'].reason=='NO_TRUNK' and len(s.tables.pairs)==2 and len(s.pool.owners)==4
    elif name in ['invalid','self_call','dial_timeout','no_answer','cancel_ringing','network_failure','duplicate_sample','no_route']:
        if name=='no_route':s.routes=[{'prefix':'9','length':4,'group':'MISSING'}]
        if name=='dial_timeout':s.enqueue(0,'OFFHOOK','1001');s.run(5000);reason='DIAL_TIMEOUT'
        else:
            dial(s,'1001',{'invalid':'7','self_call':'1001','no_route':'9001'}.get(name,'1002'))
            reason={'invalid':'INVALID','self_call':'SELF_CALL','no_answer':'NO_ANSWER','cancel_ringing':'CALLER_CANCEL','network_failure':'NETWORK_BUSY','no_route':'NO_ROUTE'}.get(name)
            if name=='cancel_ringing':s.enqueue(600,'ONHOOK','1001')
            if name=='network_failure':
                # 占用目标T时隙，模拟交换网络拒绝，但不占用用户业务资源。
                s.tables.t_maps[0][2]=8;s.enqueue(800,'OFFHOOK','1002')
            if name=='duplicate_sample':
                s.enqueue(50,'OFFHOOK','1001');s.enqueue(800,'OFFHOOK','1002');s.enqueue(900,'OFFHOOK','1002')
            s.run(10400 if name=='no_answer' else 1000)
        ok=(len(s.calls)==1 and s.calls['C1'].state=='CONNECTED') if name=='duplicate_sample' else (s.calls['C1'].reason==reason and not s.pool.owners and len(s.records)==1)
    else:raise ValueError(name)
    return s,bool(ok)

NAMES=['local_pcm','local_release','peer_release','duplicate_release','wait_onhook','stale_timer',
       'concurrent_local','busy_preserves','trunk_pcm','trunk_release','trunk_reuse','trunk_exhaustion',
       'invalid','self_call','dial_timeout','no_answer','cancel_ringing','network_failure','duplicate_sample','no_route']

def run_all():
    results=[];logs=[];records=[]
    for name in NAMES:
        s,ok=scenario(name);results.append({'name':name,'passed':ok})
        logs.extend({'scenario':name,**row} for row in s.logs)
        records.extend({'scenario':name,**row} for row in s.records)
    return {'scenarios':results,'passed':sum(x['passed'] for x in results),'total':len(results)},logs,records
