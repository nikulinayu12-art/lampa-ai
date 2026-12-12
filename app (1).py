from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import json, os

HOST='0.0.0.0'
PORT=int(os.environ.get('PORT','8000'))
BASE=os.path.dirname(os.path.abspath(__file__))

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ('/','/index.html'):
            self.send_error(404); return
        with open(os.path.join(BASE,'index.html'),'rb') as f: data=f.read()
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_POST(self):
        if self.path!='/api/chat': self.send_error(404); return
        try:
            body=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))))
            key=os.environ.get('AI_API_KEY','').strip()
            folder=os.environ.get('YANDEX_FOLDER_ID','').strip()
            if not key or not folder:
                self.reply({'error':'В Render нужны AI_API_KEY и YANDEX_FOLDER_ID'},503); return
            model=os.environ.get('AI_MODEL','aliceai-llm').strip()
            model_uri=model if model.startswith('gpt://') else f'gpt://{folder}/{model}'
            payload=json.dumps({'model':model_uri,'messages':body.get('messages',[]),'temperature':0.65},ensure_ascii=False).encode('utf-8')
            req=Request('https://ai.api.cloud.yandex.net/v1/chat/completions',data=payload,method='POST',headers={
                'Authorization':'Api-Key '+key,
                'OpenAI-Project':folder,
                'Content-Type':'application/json','Accept':'application/json'
            })
            with urlopen(req,timeout=60) as r: result=json.loads(r.read().decode('utf-8'))
            self.reply({'text':result['choices'][0]['message']['content']})
        except HTTPError as e:
            detail=e.read().decode('utf-8','replace')[:1200]
            self.reply({'error':'Yandex AI Studio API HTTP '+str(e.code)+': '+detail},502)
        except Exception as e:
            self.reply({'error':'Ошибка соединения с Yandex AI Studio: '+str(e)},502)
    def reply(self,data,status=200):
        raw=json.dumps(data,ensure_ascii=False).encode('utf-8')
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(raw))); self.send_header('Access-Control-Allow-Origin','*')
        self.end_headers(); self.wfile.write(raw)
    def log_message(self,*args): pass

HTTPServer((HOST,PORT),Handler).serve_forever()
