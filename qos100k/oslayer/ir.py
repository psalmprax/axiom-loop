"""Portable immutable quantum circuit descriptor, v1 (unitary + M only)."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib,json,re
from functools import cached_property
VERSION="qos.circuit.v1"
MAX_QUBITS=100_000
MAX_GATES=3_000_000
MAX_CIRCUIT_BYTES=64*1024*1024
MAX_SHOTS=1_000_000
MAX_JSON_DEPTH=32
ARITY={**{g:1 for g in ("H","S","SDG","X","Y","Z","T","TDG","M")},
       **{g:2 for g in ("CX","CZ","SWAP")},"CCX":3,"CCZ":3}
TLIKE={"CCX","CCZ"}

def exact_integer(x,lo,hi,label):
    if type(x)is not int or not lo<=x<=hi:raise ValueError(label)
    return x

def canonical(x):
    # Reject NaN and infinity; use a stable, encoding-independent representation.
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha_bytes(raw):return hashlib.sha256(raw).hexdigest()

def validate_json_result(x,depth=0,*,nodes=None):
    """Bounded JSON tree before serialization: no Python objects or floats."""
    if nodes is None:nodes=[0]
    nodes[0]+=1
    if depth>MAX_JSON_DEPTH or nodes[0]>1_000_000:raise ValueError("result JSON tree budget")
    if x is None or type(x) in (str,int,bool):return
    if type(x)is list:
        for v in x:validate_json_result(v,depth+1,nodes=nodes)
        return
    if type(x)is dict:
        if any(type(k)is not str for k in x):raise ValueError("JSON object keys must be strings")
        for v in x.values():validate_json_result(v,depth+1,nodes=nodes)
        return
    raise ValueError("result must contain exact JSON primitives; decimal estimates use strings")

@dataclass(frozen=True)
class Circuit:
    qubits:int
    gates:tuple[tuple,...]
    measure:tuple[int,...]
    def json(self):
        return {"version":VERSION,"qubits":self.qubits,"gates":[list(g)for g in self.gates],"measure":list(self.measure)}
    @cached_property
    def measurements(self):return len(self.measure)+sum(g[0]=="M" for g in self.gates)
    @cached_property
    def toffoli_like(self):return sum(g[0]in TLIKE for g in self.gates)
    @cached_property
    def canonical_bytes(self):return canonical(self.json())
    @cached_property
    def hash(self):return sha_bytes(self.canonical_bytes)

def parse(x):
    if type(x)is not dict or set(x)!={"version","qubits","gates","measure"} or x["version"]!=VERSION:raise ValueError("unknown or malformed circuit ABI")
    n=exact_integer(x["qubits"],1,MAX_QUBITS,"qubit budget")
    gs=x["gates"];ms=x["measure"]
    if type(gs)is not list or len(gs)>MAX_GATES:raise ValueError("gate budget")
    if type(ms)is not list or len(ms)>n:raise ValueError("measurement budget")
    gates=[]
    for g in gs:
        if type(g)is not list or not g or type(g[0])is not str or g[0]not in ARITY or len(g)!=1+ARITY[g[0]]:raise ValueError("unknown gate or arity")
        w=g[1:]
        if any(type(q)is not int or not 0<=q<n for q in w) or len(set(w))!=len(w):raise ValueError("wire range or alias")
        gates.append(tuple(g))
    if any(type(q)is not int or not 0<=q<n for q in ms) or len(set(ms))!=len(ms):raise ValueError("terminal measurement range or duplicate")
    c=Circuit(n,tuple(gates),tuple(ms))
    if c.measurements==0:raise ValueError("at least one declared measurement required")
    if len(c.canonical_bytes)>MAX_CIRCUIT_BYTES:raise ValueError("serialized IR budget")
    return c

def valid_namespace(x):
    if type(x)is not str or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}",x):raise ValueError("invalid namespace")
    return x
def valid_job_id(x):
    if type(x)is not str or not re.fullmatch(r"[0-9a-f]{32}",x):raise ValueError("invalid job identifier")
    return x
def is_sha(x):return type(x)is str and re.fullmatch(r"[0-9a-f]{64}",x)is not None

def batch_seed(seed,request_sha,start,count):
    """Stable batch seed, independent of job ID, worker, retry or clock."""
    exact_integer(seed,0,(1<<63)-1,"seed")
    # JSON-coded unambiguous domain separator; seed fits signed SQLite + Stim.
    return int.from_bytes(hashlib.sha256(canonical(["qos.batch.seed.v1",seed,request_sha,start,count])).digest()[:8],"big") & ((1<<63)-1)
