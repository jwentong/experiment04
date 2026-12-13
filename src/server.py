"""单机教学操作台，仅绑定本机，所有操作调用同一个Project实例。"""
import json,traceback
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from src.project import Project
from src.scenarios import dial

class Handler(BaseHTTPRequestHandler):
    exchange=Project()
    def send(self,status,body,content='application/json; charset=utf-8'):
        raw=body if isinstance(body,bytes) else json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',content);self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if self.path=='/':self.send(200,Path('web/index.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/api/state':
            try:self.send(200,{'time_ms':self.exchange.now,**self.exchange.snapshot()})
            except Exception as e:traceback.print_exc();self.send(500,{'error':str(e),'type':type(e).__name__})
        else:self.send(404,{'error':'地址不存在'})
    def do_POST(self):
        if self.path!='/api/event':self.send(404,{'error':'地址不存在'});return
        try:
            data=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))));s=self.exchange
            if data['kind']=='RESET':Handler.exchange=Project()
            elif data['kind']=='ADVANCE':s.run(s.now+int(data['ms']))
            else:
                # 外线事件按呼叫编号关联，不能受界面当前所选分机影响。
                user=data.get('user') if data['kind'] in ['OFFHOOK','ONHOOK','DIGIT'] else None
                s.enqueue(s.now,data['kind'],user,data.get('value'),data.get('call_id'));s.run(s.now)
            self.send(200,{'time_ms':self.exchange.now,**self.exchange.snapshot()})
        except (ValueError,KeyError) as e:self.send(400,{'error':str(e)})
        except Exception as e:traceback.print_exc();self.send(500,{'error':str(e),'type':type(e).__name__})

if __name__=='__main__':
    print('打开 http://127.0.0.1:8040 ，Ctrl+C停止。')
    HTTPServer(('127.0.0.1',8040),Handler).serve_forever()
