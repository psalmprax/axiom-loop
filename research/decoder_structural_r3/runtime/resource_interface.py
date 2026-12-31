"""Portable bounded runtime resource contract, not a physical operating system.

CPU exact integer backend implemented. GPU remains explicitly unadmitted until
an independently verified exact-integer kernel ABI, implementation identity,
and resource/semantics proofs exist. Device presence is not proof.
"""
from dataclasses import dataclass,asdict
import hashlib,json,platform,shutil,subprocess
from threading import Lock
from heisenberg import evaluate_batch,validate,MAX_TERMS,MAX_WORK

ABI="axiom.observable-exact-runtime.v1"
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

@dataclass(frozen=True)
class Request:
    backend:str
    n:int
    gates:tuple
    queries:tuple
    max_terms:int=4096
    max_term_visits:int=100000
    max_forward_support:int=65536
    max_forward_total_support:int=65536
    def __post_init__(self):
        validate(self.n,self.gates,self.queries)
        object.__setattr__(self,"gates",tuple(tuple(x)for x in self.gates))
        object.__setattr__(self,"queries",tuple(tuple(x)for x in self.queries))

def hardware_probe():
    gpu={"present":"unknown","admitted":False,"reason":"no certified exact GPU implementation"}
    path=shutil.which("nvidia-smi")
    if path:
        try:
            p=subprocess.run([path,"--query-gpu=name,memory.total","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=3)
            if p.returncode==0:gpu.update(present=bool(p.stdout.strip()),devices=p.stdout.strip().splitlines())
        except (OSError,subprocess.TimeoutExpired):pass
    return {"cpu":{"architecture":platform.machine(),"admitted":True,"integer_mode":"exact Python arbitrary precision"},"gpu":gpu}

class Runtime:
    def __init__(self,total_terms=8192,total_work=200000,total_forward_support=65536):
        for x,m in [(total_terms,MAX_TERMS),(total_work,MAX_WORK),(total_forward_support,1000000)]:
            if type(x)is not int or not 1<=x<=m:raise ValueError("invalid pool")
        self._caps=(total_terms,total_work,total_forward_support);self._used=[0,0,0];self._lock=Lock()
    def metrics(self):
        with self._lock:return {"capacity":list(self._caps),"reserved":self._used[:],"units":["operator terms","operator term visits","forward support records"]}
    def execute(self,request):
        from axiom_gtc.exact_frame_simulator import FactoredFrameSimulator
        if type(request)is not Request:raise ValueError("invalid descriptor")
        if request.backend!="cpu-exact":
            raise ValueError("backend unavailable or lacks certified exact semantics")
        validate(request.n,request.gates,request.queries)
        for x,m in [(request.max_terms,MAX_TERMS),(request.max_term_visits,MAX_WORK),(request.max_forward_support,1000000),(request.max_forward_total_support,1000000)]:
            if type(x)is not int or not 1<=x<=m:raise ValueError("request bound")
        if request.max_forward_support>request.max_forward_total_support:raise ValueError("forward support incoherent")
        # Work reservation is aggregate over all observables; evaluator
        # receives a conservative per-query share and tracks overflow.
        per_query=max(1,request.max_term_visits//len(request.queries))
        if request.max_term_visits<len(request.queries):raise ValueError("insufficient aggregate work")
        lease=(request.max_terms,request.max_term_visits,request.max_forward_total_support)
        with self._lock:
            if any(u+r>c for u,r,c in zip(self._used,lease,self._caps)):raise OverflowError("runtime resource lease denied")
            self._used=[u+r for u,r in zip(self._used,lease)]
        try:
            f=lambda n:FactoredFrameSimulator(n,max_support=request.max_forward_support,max_total_support=request.max_forward_total_support)
            v,r=evaluate_batch(request.n,request.gates,request.queries,f,term_budget=request.max_terms,work_budget=per_query)
            return v,{"abi":ABI,"request_sha256":digest(asdict(request)),"backend":"cpu-exact","resource_lease":list(lease),
                      "per_query_term_visit_cap":per_query,"measurement":r}
        finally:
            with self._lock:self._used=[u-r for u,r in zip(self._used,lease)]
