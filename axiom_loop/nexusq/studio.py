"""Local graphical NEXUS-Q Studio, deliberately not a native desktop compositor."""
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import secrets
import threading
from . import compile_source,execute,capabilities
from .optimizer import optimize,verify

MAX_UI_SLOTS=10_000_000
HTML=Path(__file__).with_name('studio.html').read_text(encoding='utf-8')

def create_server(port=0):
    token=secrets.token_urlsafe(32); lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def host(self):return f'127.0.0.1:{self.server.server_port}'
        def respond(self,status,payload,content_type='application/json; charset=utf-8'):
            data=(json.dumps(payload,allow_nan=False) if content_type.startswith('application/json') else payload).encode('utf-8')
            self.send_response(status);self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if self.headers.get('Host')!=self.host():return self.respond(403,{'error':'loopback host required'})
            if self.path=='/':return self.respond(200,HTML.replace('__NEXUS_TOKEN__',token),'text/html; charset=utf-8')
            if self.path=='/studio.css':return self.respond(200,Path(__file__).with_name('studio.css').read_text(),'text/css; charset=utf-8')
            if self.path=='/studio.js':return self.respond(200,Path(__file__).with_name('studio.js').read_text(),'application/javascript; charset=utf-8')
            if self.path=='/api/v1/capabilities':return self.respond(200,capabilities())
            self.respond(404,{'error':'not found'})
        def do_POST(self):
            if (self.path!='/api/v1/job' or self.headers.get('Host')!=self.host() or self.headers.get('Origin')!=f'http://{self.host()}' or not secrets.compare_digest(self.headers.get('X-Nexus-Token',''),token)):
                return self.respond(403,{'error':'local authorization required'})
            if not lock.acquire(blocking=False):return self.respond(429,{'error':'another job is running'})
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=400000 or self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('request size or type')
                self.connection.settimeout(8);raw=self.rfile.read(length)
                if len(raw)!=length:raise ValueError('incomplete request')
                data=json.loads(raw)
                if type(data) is not dict or set(data)-{'action','source','shots','seed','certify'}:raise ValueError('request schema')
                program=compile_source(data.get('source'))
                action=data.get('action')
                if action=='compile':result={'program':program.to_dict(),'sha256':program.digest}
                elif action=='optimize':
                    out,proof=optimize(program);result={'program':out.to_dict(),'proof':proof,'verification':verify(program,out,proof)}
                elif action=='run':
                    shots=data.get('shots');copies=program.copies if program.copies is not None else (1024 if shots is None else shots)
                    if type(copies) is not int or not 1<=copies<=MAX_UI_SLOTS//program.width:raise ValueError('Studio limit: 10 million independent preparation slots')
                    result=execute(program,shots=shots,seed=data.get('seed',0),certify=data.get('certify',False))
                else:raise ValueError('unknown action')
                self.respond(200,result)
            except (ValueError,TypeError,ArithmeticError,ImportError,OSError) as exc:self.respond(400,{'error':str(exc)})
            finally:lock.release()
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)

def serve(port=8751):
    server=create_server(port);print(f'NEXUS-Q Studio: http://127.0.0.1:{server.server_port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
