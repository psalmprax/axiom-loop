"""Independent C/host protocol verifier with real Rust worker and socketpair."""
import argparse
import ctypes as C
import io
import json
import os
import signal
import subprocess
import sys
from pathlib import Path
import random
import socket
import tempfile
import threading
import time
import zlib
from host_bridge import encode, decode, dispatch, serve, exact_read, read_request, run_worker, FRAME, MAX64

class Bridge(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ("seq","n","arg","started","count","hash","replay_count","replay_hash","replay_rng","replay_done")]+[(n,C.c_uint32) for n in ("status","op","sent","received","stale")]+[("tx",C.c_uint8*64),("rx",C.c_uint8*64)]
SEND=C.CFUNCTYPE(C.c_int,C.c_uint8,C.c_void_p)
RECV=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_uint8),C.c_void_p)
def bind(path):
    l=C.CDLL(str(path.resolve()))
    l.nx_bridge_parity.argtypes=[C.c_uint64,C.c_uint64];l.nx_bridge_parity.restype=C.c_uint64
    l.nx_bridge_begin.argtypes=[C.POINTER(Bridge),C.c_uint32,C.c_uint64,C.c_uint64,C.c_uint64];l.nx_bridge_begin.restype=C.c_int
    l.nx_bridge_step.argtypes=[C.POINTER(Bridge),C.c_uint64,SEND,RECV,C.c_void_p];l.nx_bridge_step.restype=C.c_uint32
    return l

def parity(n,m):
    return sum((i&m).bit_count()%2 for i in range(n))

def ghz(n):
    x=42;count=0;h=14695981039346656037
    for _ in range(n):
        x^=x>>12;x^=(x<<25)&MAX64;x^=x>>27
        # Same mathematical cutoff independently implemented as base-2^32 division.
        one=int(((x*2685821657736338717)%(1<<64))//(1<<32)>=3665983897)
        count+=one
        h=((h^(((1<<40)-1) if one else 0))*1099511628211)%(1<<64)
    return count,h

class Wire:
    def __init__(self, respond, limit=17):
        self.tx=bytearray();self.rx=bytearray();self.respond=respond;self.limit=limit
        self.quota=limit;self.readquota=limit;self.send_error=False;self.recv_error=False;self.error=None
        @SEND
        def tx(v,_):
            if self.send_error:return -1
            if not self.quota:return 0
            self.quota-=1;self.tx.append(v)
            if len(self.tx)==64:
                try:self.rx.extend(self.respond(bytes(self.tx)))
                except Exception as e:self.error=e;return -1
            return 1
        @RECV
        def rx(out,_):
            if self.recv_error:return -1
            if not self.readquota or not self.rx:return 0
            self.readquota-=1;out[0]=self.rx.pop(0);return 1
        self.send=tx;self.recv=rx
    def advance(self,lib,b,tick):
        self.quota=self.readquota=self.limit
        return lib.nx_bridge_step(C.byref(b),tick,self.send,self.recv,None)
def good(request):
    op,seq,n,arg=decode(request);count,h=(parity(n,arg),0) if op==1 else ghz(n)
    return encode(2,op,seq,n,arg,count,h)
def transaction(l,b,op,n,arg,responder=good,expected=2,limit=17,start=100):
    assert l.nx_bridge_begin(C.byref(b),op,n,arg,start)==1
    assert l.nx_bridge_begin(C.byref(b),op,n,arg,start)==0
    w=Wire(responder,limit)
    for i in range(601):
        r=w.advance(l,b,(start+i)&MAX64)
        if r!=1:break
    assert w.error is None,repr(w.error)
    assert r==expected and b.status==r,(r,expected,b.seq,b.n)
    if r!=2:assert b.count==b.hash==0
    return b.count,b.hash
def main(lib,binary,out):
    l=bind(lib);rng=random.Random(20270101);b=Bridge()
    for _ in range(1000):
        n=rng.randrange(0,2000);m=rng.getrandbits(64)
        assert l.nx_bridge_parity(n,m)==parity(n,m)
    for k in range(64):
        n=1<<k
        for m in (0,1,1<<k,MAX64):
            expected=0 if m&(n-1)==0 else n//2
            assert l.nx_bridge_parity(n,m)==expected
    for _ in range(60):
        n=rng.randrange(2,3000);m=rng.getrandbits(64)
        assert transaction(l,b,1,n,m,limit=rng.randrange(1,65))==(parity(n,m),0)
    for n in (2,3,111,4096,4097,18000,250000):
        assert transaction(l,b,2,n,42)==ghz(n)
    # Valid CRC is recomputed for semantic corruption: integrity alone is not trust.
    def mutate(offset,x,fix_crc=True):
        def f(req):
            r=bytearray(good(req));r[offset]^=x
            if fix_crc:r[60:]=zlib.crc32(r[:60]).to_bytes(4,"little")
            return r
        return f
    def future(req):
        op,seq,n,arg=decode(req);return encode(2,op,seq+1,n,arg,parity(n,arg))
    def stale(req):
        op,seq,n,arg=decode(req);assert seq>1;return encode(2,op,seq-1,n,arg,parity(n,arg))
    faults=[mutate(a,1) for a in (0,4,5,6,7,16,24,32,40,48,56)]+[mutate(60,1,False),future]
    for f in faults:transaction(l,b,1,177,7,f,3)
    transaction(l,b,2,4097,42,mutate(40,1),3)
    transaction(l,b,2,4097,42,mutate(32,1),3)
    assert transaction(l,b,1,177,7,lambda r:stale(r)+good(r))==(parity(177,7),0)
    assert b.stale==1
    transaction(l,b,1,177,7,stale,4)
    assert b.stale==1
    def stale_bad_crc(req):
        q=bytearray(stale(req));q[60]^=1;return q
    transaction(l,b,1,177,7,stale_bad_crc,3)
    transaction(l,b,1,177,7,lambda r:stale(r)*5+good(r),3)
    assert b.stale==4
    transaction(l,b,1,177,7,lambda r:good(r)[:13],4)
    transaction(l,b,1,177,7,lambda r:b"",4,start=MAX64-100)
    for op,n,arg in [(0,2,0),(1,0,0),(1,1,0),(1,100000001,0),(2,250001,42),(2,2,41)]:
        before=bytes(b);assert not l.nx_bridge_begin(C.byref(b),op,n,arg,0) and bytes(b)==before
    b.seq=MAX64;before=bytes(b);assert not l.nx_bridge_begin(C.byref(b),1,2,0,0) and bytes(b)==before
    b=Bridge()
    for mode in ("send_error","recv_error"):
        assert l.nx_bridge_begin(C.byref(b),1,20,7,10)
        w=Wire(good,64);setattr(w,mode,True)
        assert w.advance(l,b,10)==5 and b.count==b.hash==0

    records=[]
    with tempfile.TemporaryDirectory() as td:
        cp=Path(td)
        for op,n,arg in [(1,10003,91),(1,23001,0),(1,100000,MAX64),(2,4000,42),(2,250000,42),(2,250000,42)]:
            receipts=[]
            def real(req):
                r,z=dispatch(binary,cp,req);receipts.append(z);return r
            result=transaction(l,b,op,n,arg,real)
            assert result==((parity(n,arg),0) if op==1 else ghz(n))
            records+=receipts
        assert records[-2]["fresh"]==4 and records[-1]["reused"]==4 and records[-1]["fresh"]==0
        # Actual bidirectional Unix transport, fragmented requests, clean EOF.
        client,server=socket.socketpair();log=io.StringIO();errors=[]
        def s():
            try:
                with server:serve(server,binary,cp,max_requests=2,log=log)
            except Exception as e:errors.append(str(e))
        t=threading.Thread(target=s);t.start()
        with client:
            for seq,n,arg in [(1,333,17),(3,50000,42)]:
                op=1 if seq==1 else 2
                if seq==3:
                    # Previous request ended after 13 bytes; a complete later
                    # request must resynchronize on the real socket stream.
                    client.sendall(encode(1,1,2,8123,37)[:13])
                req=encode(1,op,seq,n,arg)
                for i in range(0,64,7):client.sendall(req[i:i+7])
                reply=exact_read(client,64)
                count,h=(parity(n,arg),0) if op==1 else ghz(n)
                assert reply==encode(2,op,seq,n,arg,count,h)
        t.join(10);assert not t.is_alive() and not errors
        logs=[json.loads(line) for line in log.getvalue().splitlines()];assert len(logs)==2 and [x["seq"] for x in logs]==[1,3]
        # Excess garbage cannot keep a host request scanner searching forever.
        client,server=socket.socketpair()
        with client,server:
            client.sendall(b"x"*400)
            try:read_request(server,timeout=1)
            except ValueError as e:assert "resync budget" in str(e)
            else:raise AssertionError("unbounded resync accepted")
        # Rust supervised workers really retry both signed bogus outputs and disconnect.
        for mode in ("corrupt","disconnect"):
            def real_fault(req,mode=mode):
                r,z=dispatch(binary,cp,req,fault=mode);records.append(z);return r
            n=19001 if mode=="corrupt" else 19003
            assert transaction(l,b,2,n,42,real_fault)==ghz(n)
            assert records[-1]["worker_refusals"]>=1
        # A corrupt child checkpoint is not silently repaired or admitted.
        cpbad=cp/"op2-4000-42-4"
        victims=[p for p in cpbad.iterdir() if p.is_file() and p.name!="manifest"]
        assert victims
        victim=victims[0];saved=victim.read_bytes();victim.write_bytes(b"tamper")
        def bad(req):
            try:dispatch(binary,cp,req)
            except Exception:
                op,seq,n,arg=decode(req);return encode(2,op,seq,n,arg,status=1)
            raise AssertionError("corrupt checkpoint accepted")
        transaction(l,b,2,4000,42,bad,3)
        assert victim.read_bytes()==b"tamper";victim.write_bytes(saved)
    # Bounded timeout must reap the coordinator and kill its own descendants.
    # Linux may briefly leave an exited child as a zombie until PID1 reaps it.
    pid=None
    try:
        try:
            run_worker([sys.executable,"-c",
                        "import subprocess,time; c=subprocess.Popen(['sleep','30'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); print(c.pid,flush=True);time.sleep(30)"],
                       timeout=.25)
        except subprocess.TimeoutExpired as e:
            pid=int(e.stdout.strip())
        else:raise AssertionError("worker deadline not enforced")
        def living(child):
            try:return Path(f"/proc/{child}/stat").read_text().rsplit(")",1)[1].split()[0]!="Z"
            except (FileNotFoundError, ProcessLookupError):return False
        for _ in range(40):
            if not living(pid):break
            time.sleep(.025)
        assert not living(pid),"worker descendant survived process-group timeout"
    finally:
        if pid is not None and living(pid):
            try:os.kill(pid,signal.SIGKILL)
            except ProcessLookupError:pass
    out.write_text(json.dumps({"status":"passed","parity_oracle_cases":1256,"simulated_wire_success_cases":68,
        "bad_semantic_or_frame_cases":17,"timeouts":3,"io_errors":2,"invalid_inputs":7,
        "actual_rust_dispatch_receipts":records,"real_unix_transport_receipts":logs,
        "host_checkpoint_tamper_refused":True,"host_partial_request_resynchronized":True,"stale_then_valid_admitted":True,"stale_only_timed_out":True,"stale_budget_refused":True,"worker_descendant_timeout_cleaned":True,"physical_quantum_backend":False},indent=2)+"\n")
    print("R10 bridge independent host ABI, transport, worker, replay and negative panels PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("lib",type=Path);p.add_argument("worker",type=Path);p.add_argument("out",type=Path);a=p.parse_args();main(a.lib,a.worker,a.out)
