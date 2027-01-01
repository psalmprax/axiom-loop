"""Loopback-only visual control center. No network/QPU submission operations."""
import argparse,json,secrets,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import numpy as np
from .memory import VirtualMemory
from .execution import exact_job
HTML=(Path(__file__).parent/"dashboard.html").read_text()
class App:
    def __init__(self,capacity=10_000_000,backend="paged"):
        if backend=="adaptive":
            from .adaptive import AdaptiveMemory
            self.memory=AdaptiveMemory(capacity)
        elif backend=="paged":self.memory=VirtualMemory(capacity)
        else:raise ValueError("backend")
        self.lease=None;self.lock=threading.RLock();self.token=secrets.token_urlsafe(32);self.rng=np.random.default_rng()
    def status(self):
        return dict(**self.memory.stats(),counts=self.memory.state_counts(self.lease) if self.lease else [0]*11,execution="local ideal CPU simulation",lease=self.lease is not None)
    def action(self,body):
        if not isinstance(body,dict) or type(body.get("action"))is not str:raise ValueError("action")
        op=body["action"];m=self.memory;l=self.lease
        if op=="allocate":
            if l is not None:raise ValueError("already allocated")
            self.lease=m.allocate(0,m.capacity,1);out={"allocated":m.capacity}
        elif op=="exact":
            out=exact_job(body.get("qubits"),body.get("gates"))
        else:
            if l is None:raise ValueError("allocate memory first")
            if op=="gate":m.apply(l,body.get("gate"));out={"gate":body.get("gate")}
            elif op=="fuse":out=m.apply_sequence(l,body.get("gates"))
            elif op=="measure_product":out=m.measure_product_z(l,self.rng)
            elif op=="reset":m.reset_product(l);out={"reset":l.count}
            elif op=="bell":m.prepare_bell(l);out=m.bell_correlations(l)
            elif op=="bell_x":m.bell_pauli(l,"X");out=m.bell_correlations(l)
            elif op=="bell_z":m.bell_pauli(l,"Z");out=m.bell_correlations(l)
            elif op=="correlations":out=m.bell_correlations(l)
            elif op=="measure":out=m.measure_bell_z(l,self.rng)
            elif op=="release":
                m.release(l,discard=body.get("discard"));self.lease=None;out={"released":l.count}
            else:raise ValueError("unknown action")
        return {"result":out,"status":self.status()}
def create_server(app,port=0):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def _valid_host(self):return self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"
        def send_value(self,code,value,content="application/json; charset=utf-8"):
            raw=json.dumps(value,allow_nan=False).encode() if content.startswith("application/json") else value.encode()
            self.send_response(code);self.send_header("Content-Type",content);self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'");self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            if not self._valid_host():self.send_value(403,{"error":"local host only"});return
            u=urlparse(self.path)
            try:
                with app.lock:
                    if u.path=="/":self.send_value(200,HTML.replace("__VQC_TOKEN__",app.token),"text/html; charset=utf-8")
                    elif u.path=="/api/v1/status":self.send_value(200,app.status())
                    elif u.path=="/api/v1/addresses":
                        q=parse_qs(u.query);self.send_value(200,app.memory.inspect(int(q.get("start",["0"])[0]),int(q.get("count",["64"])[0])))
                    else:self.send_value(404,{"error":"not found"})
            except (ValueError,TypeError) as e:self.send_value(400,{"error":str(e)})
        def do_POST(self):
            if self.path!="/api/v1/action" or not self._valid_host() or not secrets.compare_digest(self.headers.get("X-VQC-Token",""),app.token) or self.headers.get("Origin",f"http://127.0.0.1:{self.server.server_port}")!=f"http://127.0.0.1:{self.server.server_port}":
                self.send_value(403,{"error":"local authorization"});return
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=65536 or self.headers.get("Content-Type","").split(";")[0]!="application/json":raise ValueError("request size/type")
                self.connection.settimeout(10);body=json.loads(self.rfile.read(size))
                with app.lock:self.send_value(200,app.action(body))
            except (ValueError,TypeError,KeyError,MemoryError,ArithmeticError,ImportError) as e:self.send_value(400,{"error":str(e)})
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)
def main():
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8750);p.add_argument("--capacity",type=int,default=10_000_000);p.add_argument("--allocate",action="store_true");p.add_argument("--backend",choices=("adaptive","paged"),default="paged");a=p.parse_args()
    app=App(a.capacity,a.backend)
    if a.allocate:app.action({"action":"allocate"})
    server=create_server(app,a.port);print(f"NEXUS-QOS local dashboard: http://127.0.0.1:{server.server_port}",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
