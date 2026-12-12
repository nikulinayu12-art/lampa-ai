from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import json, os

HOST = '0.0.0.0'
PORT = int(os.environ.get('PORT', '8000'))
BASE = os.path.dirname(os.path.abspath(__file__))

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ('/', '/index.html'):
            self.send_error(404); return
        data = open(os.path.join(BASE, 'index.html'), 'rb').read()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_POST(self):
        if self.path != '/api/chat':
            self.send_error(404); return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            key = os.environ.get('AI_API_KEY')
            if not key:
                self.reply({'error':'AI_API_KEY не настроен. Включён демонстрационный режим.'}, 503); return
            url = os.environ.get('AI_BASE_URL', 'https://api.openai.com/v1/chat/completions')
            payload = json.dumps({'model': os.environ.get('AI_MODEL','gpt-4o-mini'), 'messages': body.get('messages', []), 'temperature': 0.65}).encode()
            req = Request(url, data=payload, headers={'Authorization':'Bearer '+key, 'Content-Type':'application/json'})
            with urlopen(req, timeout=60) as r: result = json.loads(r.read())
            text = result['choices'][0]['message']['content']
            self.reply({'text':text})
        except Exception as e:
            self.reply({'error':'Не удалось связаться с моделью: '+str(e)}, 502)
    def reply(self, data, status=200):
        raw=json.dumps(data, ensure_ascii=False).encode(); self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(raw)))
        self.send_header('Access-Control-Allow-Origin','*'); self.end_headers(); self.wfile.write(raw)
    def log_message(self, *args): pass

HTTPServer((HOST, PORT), Handler).serve_forever()
