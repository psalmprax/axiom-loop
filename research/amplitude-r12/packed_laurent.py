"""Variable-degree, self-delimiting 70-word Laurent factorization.
Exact classical reference, not a native reversible gate implementation.
"""
from pathlib import Path
import json,random,time
from collections import Counter
import pivot_free as F
def reciprocal(f):
    assert f and f[0]
    h=[F.inv(f[0])]
    for k in range(1,len(f)):
        h.append(F.mul(h[0],F.xor(F.mul(f[i],h[k-i])for i in range(1,k+1))))
    return h
def encode(t):
    assert len(t)==70
    tail=list(t);packed=[];ds=[]
    while any(tail):
        d=next(i+1 for i,c in enumerate(tail)if c)
        if 2*d>len(tail):return None,ds
        f=tail[d-1:];h=reciprocal(f)
        block=[0]*(d-1)+h[:d+1]
        assert len(block)==2*d and block[d-1]
        packed+=block;ds.append(d);tail=h[d+1:]
        assert len(packed)+len(tail)==70
    return packed+tail,ds
def parse(p):
    assert len(p)==70
    i=0;blocks=[]
    while any(p[i:]):
        d=next(j+1 for j,c in enumerate(p[i:])if c)
        if i+2*d>len(p):return None
        blocks.append((d,p[i+d-1:i+2*d]))
        i+=2*d
    return blocks
def inverse(p):
    blocks=parse(p)
    if blocks is None:return None
    tail=[0]*(70-2*sum(d for d,h in blocks))
    for d,h in reversed(blocks):
        tail=[0]*(d-1)+reciprocal(h+tail)
    assert len(tail)==70
    return tail
def rational(p):
    blocks=parse(p)
    if blocks is None:return None
    N=[];D=[1]
    for d,h in reversed(blocks):
        q=h[::-1]
        N,D=D,F.add(F.product(q,D),N)
    assert D
    k=F.inv(D[-1]);return F.scale(N,k),F.scale(D,k)
def recover(t,b=0):
    F.COUNT.clear();p,ds=encode(t)
    if p is None:return None,dict(reason='truncated pivot',degrees=ds)
    forward_ops=dict(F.COUNT)
    assert inverse(p)==t
    N,D=rational(p)
    assert len(D)-1==sum(ds)
    roots=[x for x in range(F.FIELD)if not F.evalp(D,x)]
    if len(roots)!=len(D)-1 or b in roots:return None,dict(reason='invalid support',degrees=ds)
    Dp=F.deriv(D)
    A={x:F.mul(F.evalp(N,x),F.inv(F.evalp(Dp,x)))for x in roots}
    if not all(A.values())or F.moments(A)!=t:return None,dict(reason='invalid amplitude',degrees=ds)
    return {x^b:F.mul(a,F.inv(x^b))for x,a in A.items()},dict(degrees=ds,forward_ops=forward_ops,packed=p)
def main():
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'shtuka-r11/algebra'))
    import guard_r10 as R
    rng=random.Random(12190843)
    start=time.time();rows=[]
    def test(fam,E,b,expected_d=None):
        A,t=F.canonical(E,b)
        dec,rec=recover(t,b)
        assert dec==E,(fam,b,rec)
        if expected_d is not None:assert rec['degrees'][0]==expected_d,(expected_d,rec)
        rows.append(dict(family=fam,weight=len(E),shift=b,root_zero=0 in A,**rec))
        if len(rows)%100==0:print('passed',len(rows),flush=True)
    for f,e in R.scope['generate'](12190844):
        E={R.ANTI[j]:v for j,v in e.items()}
        for b in sorted({0,1,next(iter(E),13)}):test('oldchart:'+f,E,b)
    # Force every attainable initial order d for every weight, including all
    # one-quotient degree35 cases, and guaranteed shifted root-zero.
    for w in range(1,36):
        for d in range(1,w+1):
            b=rng.randrange(1,F.FIELD);X=[0]+rng.sample([x for x in range(1,F.FIELD)if x!=b],w-1)
            c=next(x for x in range(F.FIELD)if x not in X)
            D=[1]
            for x in X:D=F.product(D,[x,1])
            N=[1]
            for _ in range(w-d):N=F.product(N,[c,1])
            A={x:F.mul(F.evalp(N,x),F.inv(F.evalp(F.deriv(D),x)))for x in X}
            E={x^b:F.mul(a,F.inv(x^b))for x,a in A.items()}
            test('forced_order',E,b,d)
    # Inject non-legal sparse terms plus random unrelated words.
    neg=[]
    for k in range(60):
        b=rng.randrange(F.FIELD)
        if k<30:
            A={x:rng.randrange(1,F.FIELD)for x in rng.sample(range(F.FIELD),36+k%5)};t=F.moments(A)
        elif k<40:t=F.moments({b:rng.randrange(1,F.FIELD)})
        else:t=[rng.randrange(F.FIELD)for _ in range(70)]
        dec,rec=recover(t,b);assert dec is None,(k,rec)
        neg.append(dict(i=k,**rec))
    high=[r for r in rows if r['weight']==35]
    report=dict(schema='R12-self-delimiting-laurent-v1',passed=len(rows),forced=sum(r['family']=='forced_order' for r in rows),zero_roots=sum(r['root_zero']for r in rows),max_initial_order=max(r['degrees'][0]for r in rows if r['degrees']),negatives_rejected=len(neg),weight35_cases=len(high),mean_weight35_forward_products=sum(r['forward_ops'].get('nonzero_products',0)for r in high)/len(high),worst_weight35_forward_products=max(r['forward_ops'].get('nonzero_products',0)for r in high),runtime_seconds=time.time()-start,rows=rows,negatives=neg)
    (Path(__file__).parent/'packed-receipt.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in report.items()if k not in ('rows','negatives')},indent=2))
if __name__=='__main__':main()
