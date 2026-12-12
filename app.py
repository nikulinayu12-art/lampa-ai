from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
import json, os, uuid, time, ssl

HOST = '0.0.0.0'
PORT = int(os.environ.get('PORT', '8000'))
BASE = os.path.dirname(os.path.abspath(__file__))
_token = None
_token_exp = 0

def get_gigachat_token(auth_key):
    global _token, _token_exp
    if _token and time.time() < _token_exp - 60:
        return _token
    req = Request(
        'https://ngw.devices.sberbank.ru:9443/api/v2/oauth',
        data=urlencode({'scope': os.environ.get('GIGACHAT_SCOPE', 'GIGACHAT_API_PERS')}).encode(),
        headers={
            'Authorization': 'Basic ' + auth_key.strip(),
            'RqUID': str(uuid.uuid4()),
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json'
        }, method='POST')
    with urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode())
    _token = data['access_token']
    _token_exp = int(data.get('expires_at', int(time.time()*1000)+1700000))/1000
    return _token

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ('/', '/index.html'):
            self.send_error(404); return
        with open(os.path.join(BASE, 'index.html'), 'rb') as f: data=f.read()
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_POST(self):
        if self.path != '/api/chat': self.send_error(404); return
        try:
            body=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))))
            auth_key=os.environ.get('AI_API_KEY','').strip()
            if not auth_key:
                self.reply({'error':'AI_API_KEY не задан в Render'} ,503); return
            token=get_gigachat_token(auth_key)
            payload=json.dumps({
                'model': os.environ.get('AI_MODEL','GigaChat'),
                'messages': body.get('messages',[]),
                'temperature': 0.65
            },ensure_ascii=False).encode('utf-8')
            req=Request('https://gigachat.devices.sberbank.ru/api/v1/chat/completions',data=payload,
                headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','Accept':'application/json'},method='POST')
            with urlopen(req,timeout=60) as r: result=json.loads(r.read().decode())
            self.reply({'text':result['choices'][0]['message']['content']})
        except HTTPError as e:
            detail=e.read().decode('utf-8','replace')[:1500]
            self.reply({'error':'GigaChat API вернул HTTP '+str(e.code)+': '+detail},502)
        except Exception as e:
            self.reply({'error':'Ошибка подключения к GigaChat: '+str(e)},502)
    def reply(self,data,status=200):
        raw=json.dumps(data,ensure_ascii=False).encode('utf-8')
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(raw))); self.send_header('Access-Control-Allow-Origin','*')
        self.end_headers(); self.wfile.write(raw)
    def log_message(self,*args): pass

HTTPServer((HOST,PORT),Handler).serve_forever()
