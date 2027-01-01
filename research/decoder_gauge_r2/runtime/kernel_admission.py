"""Bounded signed-reversible kernel admission and dispatch (not a general quantum OS).

Only X, CX, CCX, Z, CZ, CCZ, SWAP with distinct in-range wires are accepted.
No global phase quotient, approximation, H/T, measurement, dynamic code or I/O.
The independent verifier uses the Boolean degree bound and a complete
low-weight evaluation set (Möbius interpolation), not the ANF engine.
"""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
import json
from math import comb

VERSION = "axiom.kernel.signed-reversible.v1"
MAX_WIRES = 96
MAX_GATES = 8192
MAX_TERMS = 100_000
MAX_SAMPLES = 20_000
MAX_REPLAY = 10_000_000
ARITY = {"X":1, "CX":2, "CCX":3, "Z":1, "CZ":2, "CCZ":3,"SWAP":2}
TLIKE = {"CCX","CCZ"}

def digest(x):
    return sha256(json.dumps(x, sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

@dataclass(frozen=True)
class Kernel:
    wires: int
    clean: tuple[int,...]
    gates: tuple[tuple,...]

    def canonical(self):
        return {"abi":VERSION,"wires":self.wires,"clean":list(self.clean),
                "gates":[list(g) for g in self.gates]}

    @property
    def hash(self): return digest(self.canonical())

    @property
    def cost(self):
        return {"t_like":sum(g[0] in TLIKE for g in self.gates),
                "gates":len(self.gates),"wires":self.wires}

def parse(x):
    if type(x) is not dict or set(x)!={"abi","wires","clean","gates"} or x["abi"]!=VERSION:
        raise ValueError("unknown or malformed ABI")
    n=x["wires"]
    if type(n) is not int or not 1<=n<=MAX_WIRES: raise ValueError("wire limit")
    clean=x["clean"]
    if type(clean) is not list or any(type(i) is not int or not 0<=i<n for i in clean) or clean!=sorted(set(clean)):
        raise ValueError("clean wire list")
    gates=x["gates"]
    if type(gates) is not list or len(gates)>MAX_GATES: raise ValueError("gate limit")
    out=[]
    for g in gates:
        if type(g) is not list or not g or type(g[0]) is not str or g[0] not in ARITY or len(g)!=1+ARITY[g[0]]:
            raise ValueError("opcode or arity")
        w=g[1:]
        if any(type(i) is not int or not 0<=i<n for i in w) or len(set(w))!=len(w):
            raise ValueError("wire range or alias")
        out.append(tuple(g))
    return Kernel(n,tuple(clean),tuple(out))

def concrete(k, x):
    if type(x) is not int or not 0<=x<1<<k.wires or any(x>>i&1 for i in k.clean):
        raise ValueError("invalid input state")
    sign=0
    for op,*w in k.gates:
        if op=="SWAP":
            if ((x>>w[0])^(x>>w[1]))&1:x^=(1<<w[0])|(1<<w[1])
        elif op in ("X","CX","CCX"):
            if all(x>>i&1 for i in w[:-1]): x^=1<<w[-1]
        elif all(x>>i&1 for i in w): sign^=1
    return x,sign

def mul(a,b):
    if len(a)*len(b)>MAX_TERMS: raise OverflowError("ANF product budget")
    c=set()
    for i in a:
        for j in b:
            k=i|j
            if k in c:c.remove(k)
            else:c.add(k)
    return c

def anf(k):
    w=[set() if i in k.clean else {1<<i} for i in range(k.wires)]
    phase=set()
    for op,*inds in k.gates:
        if op=="SWAP":
            w[inds[0]],w[inds[1]]=w[inds[1]],w[inds[0]];continue
        controls=inds[:-1] if op in ("X","CX","CCX") else inds
        m={0}
        for i in controls:m=mul(m,w[i])
        if op in ("X","CX","CCX"):w[inds[-1]]^=m
        else:phase^=m
        if sum(map(len,w))+len(phase)>MAX_TERMS:raise OverflowError("ANF term budget")
    return w,phase

def degree(k):
    # A syntactic overestimate valid in the Boolean quotient.
    n=k.wires-len(k.clean)
    d=[0 if i in k.clean else 1 for i in range(k.wires)]
    phase=0
    for op,*w in k.gates:
        if op=="SWAP":d[w[0]],d[w[1]]=d[w[1]],d[w[0]]
        elif op in ("X","CX","CCX"):
            d[w[-1]]=min(n,max(d[w[-1]],sum(d[i] for i in w[:-1])))
        else:phase=min(n,max(phase,sum(d[i] for i in w)))
    return max(d+[phase])

def replay(a,b):
    d=max(degree(a),degree(b)); wires=[i for i in range(a.wires) if i not in a.clean]
    count=sum(comb(len(wires),j) for j in range(d+1))
    if count>MAX_SAMPLES or count*(len(a.gates)+len(b.gates))>MAX_REPLAY:
        raise OverflowError("independent low-weight verification budget")
    mask=sum(1<<i for i in a.clean)
    h=sha256(); done=0
    for j in range(d+1):
        for c in combinations(wires,j):
            x=sum(1<<i for i in c)
            u=concrete(a,x);v=concrete(b,x)
            if u!=v or (u[0]|v[0])&mask:raise ValueError("independent signed basis mismatch")
            h.update(f"{x}:{u[0]}:{u[1]};".encode());done+=1
    return {"degree_bound":d,"checked":done,"evaluation_sha256":h.hexdigest()}

def admit(reference,candidate,expected_reference_sha256,*,max_extra_gates=0):
    try:
        if type(max_extra_gates) is not int or not 0<=max_extra_gates<=MAX_GATES:raise ValueError("invalid cost policy")
        a=parse(reference);b=parse(candidate)
        if a.hash!=expected_reference_sha256:raise ValueError("trust anchor mismatch")
        if (a.wires,a.clean)!=(b.wires,b.clean):raise ValueError("ABI shape mismatch")
        # Default is no instruction regression, but an explicitly authorized bounded
        # gate-count tradeoff is recorded in the proof receipt.
        if not (b.cost["t_like"]<a.cost["t_like"] and b.cost["gates"]<=a.cost["gates"]+max_extra_gates):
            raise ValueError("cost policy violation")
        aa=anf(a);bb=anf(b)
        if aa!=bb or any(aa[0][i] for i in a.clean):raise ValueError("signed ANF or restoration mismatch")
        proof=replay(a,b)
        return {"passed":True,"abi":VERSION,"reference_sha256":a.hash,"candidate_sha256":b.hash,
                "reference_cost":a.cost,"candidate_cost":b.cost,"max_extra_gates":max_extra_gates,"proof":proof}
    except (ValueError,TypeError,OverflowError) as e:
        return {"passed":False,"abi":VERSION,"reason":str(e)}

@dataclass(frozen=True)
class AdmittedKernel:
    # Construct via dispatch(); tuple-backed data are immutable.
    kernel: Kernel
    used_candidate: bool
    receipt_sha256: str
    def execute(self,x): return concrete(self.kernel,x)

def dispatch(reference,candidate,expected_reference_sha256,*,max_extra_gates=0):
    # Untrusted caller receipts are never sufficient; re-admission is required.
    a=parse(reference)
    if a.hash!=expected_reference_sha256:raise ValueError("untrusted fallback reference")
    try:
        b=parse(candidate)
        # Freeze parsed snapshots before verification; mutable request lists
        # cannot change the downstream selected kernel.
        result=admit(a.canonical(),b.canonical(),expected_reference_sha256,max_extra_gates=max_extra_gates)
    except (ValueError,TypeError,OverflowError) as e:
        result={"passed":False,"abi":VERSION,"reason":str(e)}
        b=a
    k=b if result["passed"] else a
    return AdmittedKernel(k,result["passed"],digest(result)),result
