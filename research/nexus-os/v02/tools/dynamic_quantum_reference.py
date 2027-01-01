"""Independent density-matrix oracle for bounded dynamic NQL.
All complex matrix entries here are dyadic integers (scaled H), exactly representable
in binary64 for the <=20 H bound. Density entries/intermediates stay below 2**53.
"""
import ctypes as c
import json
import random
import sys
import hashlib
from pathlib import Path
import numpy as np

class Result(c.Structure):
    _fields_ = [(k,c.c_uint32) for k in ("version","qubits","measurements","operations")] + [
        ("denominator",c.c_uint64),("numerators",c.c_uint64*16)]

def oracle(qubits, rows):
    dim=2**qubits
    # Density matrix branch, numerator scaled by 2**H.
    states={0:np.diag([1]+[0]*(dim-1)).astype(complex)}
    m=h=0
    for row in rows:
        rec, val, op, *args = row
        q=args[0]
        if op=="M":
            new={}
            for branch,rho in states.items():
                for v in (0,1):
                    proj=np.diag([int((i>>q)&1==v) for i in range(dim)])
                    new[branch|(v<<m)]=proj@rho@proj
            states=new;m+=1;continue
        u=np.zeros((dim,dim),complex)
        if op=="H":h+=1
        for i in range(dim):
            bit=(i>>q)&1
            if op=="H":
                u[i&~(1<<q),i]=1
                u[i|(1<<q),i]=-1 if bit else 1
            elif op=="X":u[i^(1<<q),i]=1
            elif op=="Z":u[i,i]=1-2*bit
            elif op=="S":u[i,i]=1j if bit else 1
            elif op=="CX":u[i^(bit<<args[1]),i]=1
            else:raise AssertionError(op)
        states={k:u@rho@u.conj().T if rec is None or (k>>rec)&1==val else rho for k,rho in states.items()}
    numerators=[0]*16
    for k,rho in states.items():
        tr=np.trace(rho);assert tr.imag==0 and tr.real.is_integer()
        numerators[k]=int(tr.real)
    assert sum(numerators)==1<<h
    return (m,1<<h,numerators)

def source(n, rows):
    return ("dynamic "+str(n)+"\n"+"\n".join(
        ("if "+str(r)+" "+str(v)+" " if r is not None else "")+o+" "+" ".join(map(str,a))
        for r,v,o,*a in rows)).encode()

def main(libpath, receipt):
    lib=c.CDLL(str(Path(libpath).resolve()))
    fn=lib.nx_eval_dynamic_quantum
    fn.argtypes=[c.c_void_p,c.c_size_t,c.POINTER(Result)];fn.restype=c.c_uint32
    rng=random.Random(1012027)
    count=0;branches=0;ops=0
    def verify(n, rows):
        nonlocal count,branches,ops
        s=source(n,rows);r=Result()
        assert fn(s,len(s),c.byref(r))==0
        exp=oracle(n,rows)
        assert (r.measurements,r.denominator,list(r.numerators))==exp
        assert (r.version,r.qubits,r.operations)==(1,n,len(rows))
        count+=1;branches+=1<<r.measurements;ops+=len(rows)
        return r
    for i in range(600):
        n=rng.randrange(1,5);rows=[];m=0
        for j in range(rng.randrange(1,32)):
            choices=["H","S","Z","X"]+["CX"]*(n>=2)+["M"]*(m<4)
            o=rng.choice(choices);r=v=None
            if m and o in ("Z","X","CX") and rng.randrange(2):r=rng.randrange(m);v=rng.randrange(2)
            a=rng.randrange(n);args=[a] if o!="CX" else [a,rng.choice([x for x in range(n) if x!=a])]
            rows.append((r,v,o,*args));m+=o=="M"
        if m==0:rows.append((None,None,"M",rng.randrange(n)))
        verify(n,rows)
    # Teleport |1>, |+>, |->, |+i> through Bell measurement/feed-forward.
    tele=[]
    for label,prep,undo in [
        ("one",[("X",0)],[("X",2)]),
        ("plus",[("H",0)],[("H",2)]),
        ("minus",[("H",0),("Z",0)],[("Z",2),("H",2)]),
        ("plus_i",[("H",0),("S",0)],[("S",2)]*3+[("H",2)])]:
        rows=[(None,None,*x) for x in prep+[("H",1),("CX",1,2),("CX",0,1),("H",0),("M",0),("M",1)]]
        rows.extend([(1,1,"X",2),(0,1,"Z",2)])
        rows.extend([(None,None,*x) for x in undo+[("M",2)]])
        a=verify(3,rows)
        assert a.denominator%4==0 and list(a.numerators[:4])==[a.denominator//4]*4 and not any(a.numerators[4:])
        tele.append(label)
    hostile=[b"",b"dynamic 0\nM 0",b"dynamic 5\nM 0",b"dynamic 01\nM 0",b"dynamic 1\nM 0 extra",
        b"dynamic 1\nM 0\nif 1 1 X 0",b"dynamic 1\nM 0\nif 0 0 H 0",b"dynamic 1\nM 0\nif 0 1 M 0",
        b"dynamic 1\nM 1",b"dynamic 2\nCX 0 0\nM 0",b"dynamic 1\nH 0",b"dynamic 1\n"+b"H 0\n"*21+b"M 0",
        b"dynamic 1\n"+b"M 0\n"*5,b"dynamic 1\n"+b"X 0\n"*128+b"M 0",b"dynamic 1\nM 0\x00",
        b"dynamic 1\nM 0\n"+b" "*4096,b"dynamic 1\nM 0\nif 0 2 X 0",b"dynamic 1\nM -1"]
    for s in hostile:
        r=Result();c.memset(c.byref(r),0x55,c.sizeof(r));old=bytes(r)
        assert fn(s,len(s),c.byref(r))!=0 and bytes(r)==old
    r=Result();assert fn(None,1,c.byref(r))==1
    s=b"dynamic 1\nM 0";assert fn(s,len(s),None)==1
    buf=c.create_string_buffer(256);buf.value=s;old=bytes(buf)
    assert fn(buf,len(s),c.cast(buf,c.POINTER(Result)))==1 and bytes(buf)==old
    # Highest H/measurement/operation and qubit limits exercised simultaneously.
    rows=[(None,None,"H",i%4) for i in range(20)]+[(None,None,"M",i) for i in range(4)]+[(None,None,"X",i%4) for i in range(104)]
    verify(4,rows)
    output={"schema":"nexus.dynamic-quantum.host.v1","binary_sha256":hashlib.sha256(Path(libpath).read_bytes()).hexdigest(),
      "fresh_panels":count,"joint_branch_probabilities":branches,"executed_operations":ops,"teleportation_exact_states":tele,
      "hostile_refusals":len(hostile)+3,"oracle":"independent dense density-matrix exact dyadic numerator","physical_execution":False}
    Path(receipt).write_text(json.dumps(output,indent=2)+"\n")
    print(json.dumps(output))
if __name__=="__main__":main(*sys.argv[1:])
