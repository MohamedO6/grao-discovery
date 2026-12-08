"""Local-only screenshot collector used by the browser audit.

Paste screenshot data through this form; it only writes named JPEG guide assets.
No browser automation, third-party requests or plant-state mutations are performed.
"""
import base64
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from html import escape

DEST = Path(__file__).resolve().parents[1]/'docs/guide/assets'
PAGE = '''<!doctype html><html><head><title>GRAO guide image collector</title><style>body{font:16px Arial;max-width:700px;margin:50px auto;background:#F3F4EF;color:#252B2D}label{display:block;margin:20px 0}input,textarea,button{display:block;padding:12px;width:90%;margin-top:8px}textarea{height:90px}button{width:auto;background:#B94720;color:white;border:0}p{line-height:1.6}</style></head><body><h1>Guide image collector</h1><p>Local authoring helper. Store a screenshot of the GRAO interface in the guide asset folder.</p><form method="post"><label>Snapshot name<input name="name" required pattern="[a-z0-9-]+" aria-label="Snapshot name"></label><label>JPEG data URL<textarea name="data" required aria-label="JPEG data URL"></textarea></label><button type="submit">Save guide image</button></form><p role="status">MESSAGE</p></body></html>'''


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.respond('Ready for a screenshot.')

    def respond(self,message,status=200):
        self.send_response(status)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(PAGE.replace('MESSAGE',escape(message)).encode())

    def do_POST(self):
        size=int(self.headers.get('Content-Length','0'))
        if size>8_000_000:
            return self.respond('Image is too large.',413)
        fields=parse_qs(self.rfile.read(size).decode())
        name=fields.get('name',[''])[0]
        data=fields.get('data',[''])[0]
        if not re.fullmatch('[a-z0-9-]{1,50}',name) or not data.startswith('data:image/jpeg;base64,'):
            return self.respond('Supply a safe name and JPEG screenshot.',400)
        try:
            raw=base64.b64decode(data.split(',',1)[1],validate=True)
            if not raw.startswith(b'\xff\xd8'):
                raise ValueError('JPEG signature')
            DEST.mkdir(parents=True,exist_ok=True)
            (DEST/(name+'.jpg')).write_bytes(raw)
        except ValueError:
            return self.respond('Invalid JPEG screenshot.',400)
        self.respond('Saved '+name+'.jpg')


if __name__=='__main__':
    print('Guide image collector: http://127.0.0.1:8766',flush=True)
    HTTPServer(('127.0.0.1',8766),Handler).serve_forever()
