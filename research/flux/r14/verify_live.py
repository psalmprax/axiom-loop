"""Verify actual 36-wire archived rank42 candidate and warm plan, exact ANF."""
from bilinear import *
from pathlib import Path
import json,sys,hashlib
P=Path(__file__).parent
def verify_anf(ops,n,mod):
    k=n if mod else 2*n-1
    s=[{1<<j} for j in range(2*n+k)]
    for op,*q in ops:
        if len(set(q))!=len(q) or any(not 0<=i<len(s) for i in q):return False
        if op==33 and len(q)==2:s[q[1]]^=s[q[0]]
        elif op==49 and len(q)==3:
            a,b,c=q
            if any(x.bit_count()>1 for x in s[a]|s[b]):return False
            v=set()
            for x in s[a]:
                for y in s[b]:v.symmetric_difference_update({x|y})
            s[c]^=v
        else:return False
    if any(s[i]!={1<<i} for i in range(2*n)):return False
    for j in range(k):
        ref={1<<(2*n+j)}
        for a,b in product(range(n),repeat=2):
            if reduce_poly(1<<(a+b),mod)>>j&1:ref.add((1<<a)|(1<<(n+b)))
        if s[2*n+j]!=ref:return False
    return True
def emit_plan(terms,path):
    lines=[list(map(int,l.split())) for l in Path(path).read_text().splitlines()]
    total,active,cleanup,trials=lines[0];order=lines[1];piv=lines[2:5]
    assert sorted(order)==list(range(42)) and all(len(x)==42 for x in piv)
    rows=[[1<<i for i in range(12)]for k in range(3)];ops=[]
    def cx(k,a,b):
        rows[k][b]^=rows[k][a]
        x,y=k*12+a,k*12+b
        ops.append((33,y,x) if k==2 else (33,x,y))
    for j,i in enumerate(order):
        for k in range(3):
            # independent exhaustive coordinate recovery for physical row basis
            D={0:0}
            for h,r in enumerate(rows[k]):D.update({x^r:c|(1<<h)for x,c in tuple(D.items())})
            assert len(D)==4096
            c=D[terms[i][k]];p=piv[k][j];assert c>>p&1
            for b in bits(c):
                if b!=p:cx(k,b,p)
            assert rows[k][p]==terms[i][k]
        ops.append((49,piv[0][j],12+piv[1][j],24+piv[2][j]))
    assert sum(o[0]==33 for o in ops)==active
    for k,line in enumerate(lines[5:8]):
        assert len(line)==1+2*line[0]
        for a,b in zip(line[1::2],line[2::2],strict=True):cx(k,a,b)
        assert rows[k]==[1<<i for i in range(12)]
    assert sum(o[0]==33 for o in ops)==total and sum(o[0]==49 for o in ops)==42 and total==active+cleanup
    return tuple(ops)
def main(plan):
    terms=json.loads((P/'prior-plan.json').read_text())['terms']
    old=tuple(tuple(g) for g in json.loads((P/'incumbent-ops.json').read_text()))
    assert emit_plan(terms,P/'multi-plan.txt')==old
    new=emit_plan(terms,plan)
    assert verify_anf(old,12,0x1053) and verify_anf(new,12,0x1053)
    refused=sum(not verify_anf(new[:i]+new[i+1:],12,0x1053) for i in range(len(new)))
    oc=tuple(('cx' if o[0]==33 else 'ccx',*o[1:]) for o in old)
    nc=tuple(('cx' if o[0]==33 else 'ccx',*o[1:]) for o in new)
    return dict(old_ccx=cost(oc)[0],old_cx=cost(oc)[1],new_ccx=cost(nc)[0],new_cx=cost(nc)[1],old_depth=depth(oc,36),new_depth=depth(nc,36),exact_anf=True,omitted_gate_controls_refused=refused,omitted_gate_controls_total=len(new),operations=new)
if __name__=="__main__":print(json.dumps(main(sys.argv[1]),indent=2))
