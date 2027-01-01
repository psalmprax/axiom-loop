"""Independent tiny statevector support oracle and ABI controls."""
import collections
import itertools
import numpy as np
import pytest

from stabilizer_backend import (
    VERSION, Backend, execute, _execute, _reference_chart, _pauli_reference,
)

def dense_unitary(s, gate):
    op, *q = gate
    out=np.zeros_like(s);n=len(s)
    if op in ("H","X","Y","S","SDG","Z"):
        a=q[0];mask=1<<a
        for i,v in enumerate(s):
            b=int(bool(i&mask))
            if op=="H":
                out[i^ (mask if b else 0)] += v/np.sqrt(2)
                out[i^ (0 if b else mask)] += (-1 if b else 1)*v/np.sqrt(2)
            elif op=="X":out[i^mask]+=v
            elif op=="Y":out[i^mask]+=(1j if not b else -1j)*v
            elif op=="S":out[i]+=(1j if b else 1)*v
            elif op=="SDG":out[i]+=(-1j if b else 1)*v
            elif op=="Z":out[i]+=(-1 if b else 1)*v
    else:
        a,b=q
        for i,v in enumerate(s):
            ab=(i>>a)&1;bb=(i>>b)&1
            if op=="CX":out[i^((1<<b)if ab else 0)]+=v
            elif op=="CZ":out[i]+=(-1 if ab and bb else 1)*v
            elif op=="SWAP":out[i^((1<<a)|(1<<b) if ab!=bb else 0)]+=v
    return out


def dense_distribution(c):
    n=c["qubits"];s=np.zeros(1<<n,complex);s[0]=1
    branches=[(s,())]
    for g in list(c["gates"])+[["M",q]for q in c["measure"]]:
        if g[0]!="M":
            branches=[(dense_unitary(a,g),bits)for a,bits in branches]
        else:
            q=g[1];new=[]
            for a,bits in branches:
                for v in (0,1):
                    p=a.copy()
                    p[((np.arange(1<<n)>>q)&1)!=v]=0
                    if np.vdot(p,p).real>1e-11:new.append((p,bits+(v,)))
            branches=new
    dist=collections.defaultdict(float)
    for a,bits in branches:dist[bits]+=float(np.vdot(a,a).real)
    assert abs(sum(dist.values())-1)<1e-10
    return dist


def test_random_general_dense():
    rng=np.random.default_rng(814)
    for j in range(24):
        n=4;g=[]
        for _ in range(22):
            op=str(rng.choice(["H","S","SDG","X","Y","Z","CZ","CX","SWAP","M"]))
            q=rng.choice(n,size=2 if op in ("CZ","CX","SWAP")else 1,replace=False)
            g.append([op,*map(int,q)])
        c={"version":VERSION,"qubits":n,"gates":g,"measure":[0,1,2,3]}
        prob=dense_distribution(c);obs=collections.Counter()
        m=sum(x[0]=="M" for x in g)+4
        def observer(a):
            b=np.unpackbits(a,axis=1,bitorder="little")[:,:m]
            obs.update(map(tuple,b.tolist()))
        _execute(c,2048,710+j,observer)
        assert set(obs)<=set(prob)
        assert max(abs(obs.get(k,0)/2048-v)for k,v in prob.items())<0.08


def test_pauli_reference_against_dense():
    rng=np.random.default_rng(222)
    for _ in range(100):
        n=5;g=[]
        for j in range(30):
            op=str(rng.choice(["H","S","SDG","X","Y","Z","CZ","CX","SWAP"]))
            q=rng.choice(n,size=2 if op in ("CZ","CX","SWAP")else 1,replace=False)
            g.append([op,*map(int,q)])
        c={"version":VERSION,"qubits":n,"gates":g,"measure":[3,1,0,4]}
        r=_pauli_reference(c)[1]
        v=tuple(np.unpackbits(r,bitorder="little")[:4].tolist())
        assert v in dense_distribution(c)


def test_monomial_reference_against_dense():
    rng=np.random.default_rng(223)
    for _ in range(50):
        n=4;g=[["H",int(rng.integers(n))]for _ in range(5)]
        for j in range(15):
            op=str(rng.choice(["S","SDG","X","Y","Z","CX","CZ","SWAP","M"]))
            q=rng.choice(n,size=2 if op in ("CZ","CX","SWAP")else 1,replace=False)
            g.append([op,*map(int,q)])
        c={"version":VERSION,"qubits":n,"gates":g,"measure":[0,2,3]}
        mode,r=_reference_chart(c);assert mode=="certified-monomial"
        m=sum(x[0]=="M"for x in g)+3;v=tuple(np.unpackbits(r,bitorder="little")[:m].tolist())
        assert v in dense_distribution(c)


def test_replay_and_measurement_aliases():
    c={"version":VERSION,"qubits":6,"gates":[["H",0],["CX",0,5],["M",0],["X",5]],"measure":[5,0]}
    r=Backend.execute(c,1025,55)
    assert r["measurement_bits"]==3 and len(r["measurement_sha256"])==64
    assert Backend.verify(c,1025,55,r)["passed"]
    assert Backend.verify(c,1025,55,{**r,"measurement_sha256":"0"*64})["passed"] is False
    assert len(r["preview"]["first_shots"])==8
    assert execute(2,[("H",0),("CX",0,1),("M",0),("M",1)],32,1)["qubits"]==2


@pytest.mark.parametrize("bad",[
    {"version":VERSION,"qubits":2,"gates":[["T",0]],"measure":[0]},
    {"version":VERSION,"qubits":2,"gates":[["CCX",0,1,0]],"measure":[0]},
    {"version":VERSION,"qubits":2,"gates":[["CX",0,0]],"measure":[0]},
    {"version":VERSION,"qubits":True,"gates":[],"measure":[0]},
    {"version":VERSION,"qubits":2,"gates":[],"measure":[0,0]},
    {"version":VERSION,"qubits":2,"gates":[],"measure":[]},
])
def test_fail_closed(bad):
    with pytest.raises(ValueError):Backend.validate(bad)


def test_generic_100k_dense_refusal():
    c={"version":VERSION,"qubits":100000,"gates":[["H",0],["M",0],["H",0]],"measure":[0]}
    assert Backend.estimate(c,1)["memory_bytes"]>1_000_000_000
    with pytest.raises(ValueError,match="admission refused"):Backend.execute(c,1,1)


def test_large_terminal_pauli_reference():
    c={"version":VERSION,"qubits":2048,"gates":[["H",0],["CX",0,2047],["H",0],["S",2047]],"measure":[0,2047]}
    r=Backend.execute(c,1024,1337)
    assert r["mode"]=="certified-terminal-pauli"
    assert 400 < r["total_measured_ones"] < 1600
