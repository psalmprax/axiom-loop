"""Independent exact gate conventions; no simulator/backend import.

Dense oracle uses little-endian qubit indexing. Large Clifford oracle pulls
signed Hermitian Pauli observables backward through the actual ordered circuit.
It certifies only Pauli expectations, not an arbitrary 2^n amplitude state.
"""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
import math
import numpy as np

ARITY={"I":1,"H":1,"S":1,"SDG":1,"X":1,"Y":1,"Z":1,"T":1,"TDG":1,
       "CX":2,"CZ":2,"SWAP":2,"CCX":3,"CCZ":3,"CSWAP":3}
TOFFOLI_LIKE=frozenset({"CCX","CCZ","CSWAP"})
PAULI={"I":(0,0),"X":(1,0),"Y":(1,1),"Z":(0,1)}
MAX_WIDTH=1_000_000
MAX_GATES=5_000_000

class AuditError(ValueError): pass

def require(x,msg):
    if not x: raise AuditError(msg)

def gate_list(raw,width):
    require(type(width) is int and 1<=width<=MAX_WIDTH,"invalid width")
    require(type(raw) in (list,tuple) and len(raw)<=MAX_GATES,"invalid gates")
    out=[]
    for row in raw:
        require(type(row) in (list,tuple) and len(row)>=2 and type(row[0]) is str,"bad gate row")
        name=row[0]
        require(name in ARITY and len(row)==1+ARITY[name],"unsupported gate or arity")
        qs=tuple(row[1:])
        require(all(type(q) is int and 0<=q<width for q in qs) and len(set(qs))==len(qs),"bad/aliased wire")
        out.append((name,*qs))
    return out

def pauli_list(raw,width):
    """Sparse [(wire, letter)] representation, distinct indices, no identity factors."""
    require(type(raw) in (list,tuple),"invalid observable")
    out=[]
    for pair in raw:
        require(type(pair) in (list,tuple) and len(pair)==2,"bad Pauli factor")
        q,s=pair
        require(type(q) is int and 0<=q<width and type(s) is str and s in ("X","Y","Z"),"bad Pauli wire or letter")
        out.append((q,s))
    require(len({q for q,s in out})==len(out),"duplicate Pauli wire")
    return sorted(out)

def parse_noise(noise):
    require(type(noise) is dict and "type" in noise,"missing noise model")
    if noise["type"]=="none":
        require(set(noise)=={"type"},"unknown noiseless fields");return (Decimal(0),)*3
    require(noise["type"]=="independent_pauli_after_gate" and set(noise)=={"type","x","y","z","location"} and noise["location"]=="participating_wires","unsupported or ambiguous noise model")
    p=[]
    for k in ("x","y","z"):
        v=noise[k]
        require(type(v) in (str,int),"noise probabilities must be decimal strings/integers")
        try:d=Decimal(v)
        except Exception as exc:raise AuditError("bad probability") from exc
        require(d.is_finite() and Decimal(0)<=d<=Decimal(1),"invalid probability")
        p.append(d)
    require(sum(p)<=Decimal(1),"Pauli probabilities exceed one")
    return tuple(p)

def resource_metrics(width,gates):
    """Count explicitly operated wires; identity gates cannot establish participation."""
    parent=list(range(width));sizes=[1]*width;touched=bytearray(width);two=0
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]];a=parent[a]
        return a
    def union(a,b):
        a,b=find(a),find(b)
        if a==b:return
        if sizes[a]<sizes[b]:a,b=b,a
        parent[b]=a;sizes[a]+=sizes[b]
    h={}
    for name,*qs in gates:
        h[name]=h.get(name,0)+1
        if name!="I":
            for q in qs:touched[q]=1
            if len(qs)>1:
                two+=1
                for q in qs[1:]:union(qs[0],q)
    c={}
    for q,on in enumerate(touched):
        if on:
            r=find(q);c[r]=c.get(r,0)+1
    return dict(width=width,gate_count=len(gates),touched_wires=sum(touched),
                interacted_wires=sum(v for v in c.values() if v>1),
                largest_connected_component=max(c.values(),default=0),
                connected_components=len(c),multiwire_gates=two,
                static_toffoli_like=sum(h.get(g,0)for g in TOFFOLI_LIKE),
                static_ccx=h.get("CCX",0),static_ccz=h.get("CCZ",0),
                static_cswap=h.get("CSWAP",0),static_t_rotations=h.get("T",0)+h.get("TDG",0),
                gate_histogram=dict(sorted(h.items())))

def _mat(name):
    s=1/math.sqrt(2)
    if name=="I":return np.eye(2,dtype=complex)
    if name=="X":return np.array([[0,1],[1,0]],complex)
    if name=="Y":return np.array([[0,-1j],[1j,0]],complex)
    if name=="Z":return np.array([[1,0],[0,-1]],complex)
    if name=="H":return s*np.array([[1,1],[1,-1]],complex)
    if name=="S":return np.diag([1,1j]).astype(complex)
    if name=="SDG":return np.diag([1,-1j]).astype(complex)
    if name=="T":return np.diag([1,np.exp(1j*np.pi/4)]).astype(complex)
    if name=="TDG":return np.diag([1,np.exp(-1j*np.pi/4)]).astype(complex)
    raise AuditError("not a single-qubit gate")

def dense_state(width,gates):
    require(type(width) is int and 2<=width<=12,"dense oracle supports 2..12 qubits")
    gates=gate_list(gates,width)
    state=np.zeros(1<<width,complex);state[0]=1;ix=np.arange(1<<width,dtype=np.int64)
    for op,*qs in gates:
        if len(qs)==1:
            q=qs[0];b=1<<q;lo=ix[(ix&b)==0];hi=lo|b
            M=_mat(op);a=state[lo].copy();c=state[hi].copy()
            state[lo]=M[0,0]*a+M[0,1]*c;state[hi]=M[1,0]*a+M[1,1]*c
        elif op=="CX":
            a,b=(1<<q for q in qs);state=state[ix^np.where((ix&a)!=0,b,0)]
        elif op=="CZ":
            a,b=(1<<q for q in qs);state[((ix&a)!=0)&((ix&b)!=0)]*=-1
        elif op=="SWAP":
            a,b=(1<<q for q in qs);state=state[ix^np.where(((ix&a)!=0)!=((ix&b)!=0),a|b,0)]
        elif op=="CCX":
            a,b,c=(1<<q for q in qs);state=state[ix^np.where(((ix&a)!=0)&((ix&b)!=0),c,0)]
        elif op=="CCZ":
            a,b,c=(1<<q for q in qs);state[((ix&a)!=0)&((ix&b)!=0)&((ix&c)!=0)]*=-1
        elif op=="CSWAP":
            a,b,c=(1<<q for q in qs);state=state[ix^np.where(((ix&a)!=0)&(((ix&b)!=0)!=((ix&c)!=0)),b|c,0)]
        else:raise AuditError("unsupported dense gate")
    require(abs(float(np.vdot(state,state).real)-1)<2e-10,"dense state lost norm")
    return state

def dense_expectation(state,pauli,width):
    pauli=pauli_list(pauli,width);idx=np.arange(1<<width,dtype=np.int64)
    dest=idx.copy();phase=np.ones(len(idx),complex)
    for q,p in pauli:
        b=1<<q
        if p in ("X","Y"):dest^=b
        if p in ("Y","Z"):phase*=np.where((idx&b)!=0,-1,1)
        if p=="Y":phase*=1j
    val=np.vdot(state[dest],phase*state)
    require(abs(val.imag)<2e-10 and abs(val.real)<=1+2e-10,"invalid Hermitian expectation")
    return float(val.real)

@dataclass(frozen=True)
class CliffordResult:
    ideal:int
    modeled_flip_probability:float|None
    relevant_noise_locations:int
    noise_x_anticommutes:int
    noise_y_anticommutes:int
    noise_z_anticommutes:int

def clifford_expectation(width,gates,pauli,noise={"type":"none"}):
    """Independent Heisenberg oracle for Clifford, and exactly commuting
    non-Clifford gates. For each participating-wire Pauli fault, trace
    anti-commutation against the actual suffix observable. Noise flip parity
    is only meaningful for an ideally deterministic observable."""
    p=tuple(float(x)for x in parse_noise(noise))
    gates=gate_list(gates,width);pauli=pauli_list(pauli,width)
    x=bytearray(width);z=bytearray(width);sign=0
    for q,s in pauli:x[q],z[q]=PAULI[s]
    # Count by Pauli kind, compute parity product stably at end.
    kinds=[0,0,0,0]
    def h(q):
        nonlocal sign
        sign^=x[q]&z[q];x[q],z[q]=z[q],x[q]
    def cx(a,b):
        nonlocal sign
        sign^=x[a]&z[b]&(x[b]^z[a]^1)
        x[b]^=x[a];z[a]^=z[b]
    for op,*qs in reversed(gates):
        # Pauli noise after each gate; identity/no-op is excluded by convention.
        if op!="I":
            for q in qs:kinds[x[q]+2*z[q]]+=1
        q=qs[0]
        if op=="I":pass
        elif op=="H":h(q)
        elif op=="S":
            sign^=x[q]&(z[q]^1);z[q]^=x[q] # S† X S = -Y; S† Y S = X
        elif op=="SDG":
            sign^=x[q]&z[q];z[q]^=x[q] # S X S† = Y
        elif op=="X":sign^=z[q]
        elif op=="Y":sign^=x[q]^z[q]
        elif op=="Z":sign^=x[q]
        elif op=="CX":cx(qs[0],qs[1])
        elif op=="CZ":h(qs[1]);cx(qs[0],qs[1]);h(qs[1])
        elif op=="SWAP":
            a,b=qs;x[a],x[b]=x[b],x[a];z[a],z[b]=z[b],z[a]
        elif op in ("T","TDG"):
            require(not x[q],"non-Clifford Pauli conjugation leaves supported class")
        elif op=="CCX":
            a,b,c=qs;require(not(x[a] or x[b] or z[c]),"non-Clifford Pauli conjugation leaves supported class")
        elif op=="CCZ":
            require(not any(x[q]for q in qs),"non-Clifford Pauli conjugation leaves supported class")
        else:raise AuditError("non-Clifford Pauli conjugation leaves supported class")
    ideal=0 if any(x) else (-1 if sign else 1)
    # p(X), p(Y), p(Z). Pauli X anticommutes with Y/Z, etc.
    ax=kinds[2]+kinds[3];ay=kinds[1]+kinds[2];az=kinds[1]+kinds[3]
    if ideal==0:
        fail=None
    else:
        fact=[(kinds[1],p[1]+p[2]),(kinds[2],p[0]+p[1]),(kinds[3],p[0]+p[2])]
        s=1;logabs=0.0;zero=False
        for n,r in fact:
            if not n:continue
            u=1-2*r
            if u==0:zero=True;break
            if u<0:s*=(-1 if n%2 else 1)
            logabs+=n*math.log(abs(u))if r>0.25 else n*math.log1p(-2*r)
        fail=0.5 if zero else (-0.5*math.expm1(logabs)if s==1 else 0.5*(1+math.exp(logabs)))
    return CliffordResult(ideal,fail,sum(kinds[1:]),ax,ay,az)

def commute(a,b):
    A=dict(a);B=dict(b)
    return sum(A[q]!=B[q]for q in A.keys()&B.keys())%2==0
