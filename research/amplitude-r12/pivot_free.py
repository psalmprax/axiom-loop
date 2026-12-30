"""All-field degree-70 rational reconstruction; no fixed local chart pivots.
This is a finite-field reference decoder, not a compiled coherent circuit.
"""
import json, random, time, hashlib
from pathlib import Path
from collections import Counter
FIELD=4096; MOD=0x1053; ORDER=4095
def slowmul(a,b):
    v=0
    while b:
        if b&1:v^=a
        a<<=1
        if a&FIELD:a^=MOD
        b>>=1
    return v
EXP=[1]
for _ in range(ORDER-1):EXP.append(slowmul(EXP[-1],2))
assert len(set(EXP))==ORDER
LOG={a:i for i,a in enumerate(EXP)}
COUNT=Counter()
def mul(a,b):
    if not a or not b:return 0
    COUNT['nonzero_products']+=1
    return EXP[(LOG[a]+LOG[b])%ORDER]
def inv(a):
    assert a
    COUNT['inverses']+=1
    return EXP[-LOG[a]%ORDER]
def xor(it):
    v=0
    for a in it:v^=a
    return v
def trim(a):
    a=list(a)
    while a and not a[-1]:a.pop()
    return a
def add(a,b):
    return trim([(a[i]if i<len(a)else 0)^(b[i]if i<len(b)else 0)for i in range(max(len(a),len(b)))])
def scale(a,f):return trim([mul(x,f)for x in a])
def product(a,b):
    if not a or not b:return []
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        if x:
            for j,y in enumerate(b):
                if y:r[i+j]^=mul(x,y)
    return trim(r)
def divrem(a,b):
    a=trim(a);assert b
    c=[0]*max(0,len(a)-len(b)+1);m=inv(b[-1])
    for i in range(len(c)-1,-1,-1):
        f=mul(a[i+len(b)-1],m);c[i]=f
        if f:
            for j,x in enumerate(b):a[i+j]^=mul(f,x)
    return trim(c),trim(a)
def evalp(p,x):
    r=0
    for c in reversed(p):r=mul(r,x)^c
    return r
def deriv(p):return trim([x if i&1 else 0 for i,x in enumerate(p[1:],1)])
def gcd(a,b):
    while b:_,r=divrem(a,b);a,b=b,r
    return scale(a,inv(a[-1])) if a else []
def q(j):
    k=2*j;return [2048^slowmul(k,k)^k,1,1]
U=[1]
for j in [0]+[j for j in range(1,17)for _ in range(2)]+[17,18]:
    U=product(U,q(j))
assert len(U)==71 and U[-1]==1 and all(evalp(U,x)for x in range(FIELD))
UV=[evalp(U,x)for x in range(FIELD)]
def key(t):
    assert len(t)==70
    return trim([xor(mul(t[k],U[j+k+1])for k in range(70-j))for j in range(70)])
def moments(A):
    r=[0]*70
    for x,a in A.items():
        p=a
        for j in range(70):r[j]^=p;p=mul(p,x)
    return r
def shift(t,b):
    p=[1]
    for _ in range(69):p.append(mul(p[-1],b))
    return [xor(mul(t[j],p[k-j])for j in range(k+1)if j&k==j)for k in range(70)]
def decode(t,shifted_b=0):
    """Return original field-root -> original value; refuse inconsistent words."""
    COUNT.clear()
    G=key(t)
    if not G:
        if any(t):raise AssertionError("triangular key map")
        return {},dict(iterations=0,degree_trace=[],**COUNT)
    a,b=U[:],G; c,d=[],[1];trace=[]
    # Euclidean coefficient d records b = d G mod U.
    while len(b)>35:
        Q,r=divrem(a,b)
        trace.append((len(a)-1,len(b)-1,len(Q)-1,len(r)-1))
        a,b=b,r;c,d=d,add(c,product(Q,d))
        if not b:return None,dict(reason='zero remainder',degree_trace=trace,**COUNT)
    # Normalize and require actual degree bounds.
    if not d or len(d)>36 or len(b)>=len(d):
        return None,dict(reason='degree',degree_trace=trace,**COUNT)
    k=gcd(b,d)
    n,r=divrem(b,k);D,s=divrem(d,k)
    assert not r and not s
    lam=inv(D[-1]);N=scale(n,lam);D=scale(D,lam)
    assert divrem(product(G,D),U)[1]==N
    solve_ops=dict(COUNT)
    roots=[x for x in range(FIELD) if not evalp(D,x)]
    if len(roots)!=len(D)-1 or shifted_b in roots:return None,dict(reason='root support',degree_trace=trace,solve_ops=solve_ops)
    A={}
    di=deriv(D)
    for x in roots:
        a=mul(evalp(N,x),inv(mul(UV[x],evalp(di,x))))
        if not a:return None,dict(reason='zero amplitude',degree_trace=trace,solve_ops=solve_ops)
        A[x]=a
    if moments(A)!=t:return None,dict(reason='moment mismatch',degree_trace=trace,solve_ops=solve_ops)
    return {x^shifted_b:mul(a,inv(x^shifted_b))for x,a in A.items()},dict(iterations=len(trace),degree_trace=trace,solve_ops=solve_ops,loc_degree=len(D)-1,**COUNT)
def bm(t,b=0):
    """Independent coefficient recurrence, preserving exact degree even if root zero."""
    COUNT.clear()
    C=[1]+[0]*70;B=C[:];L=0;m=1;delta=1
    for i,v in enumerate(t):
        v^=xor(mul(C[j],t[i-j])for j in range(1,L+1))
        if not v:m+=1;continue
        P=C[:];f=mul(v,inv(delta))
        for j in range(71-m):
            if B[j]:C[j+m]^=mul(f,B[j])
        if 2*L<=i:L=i+1-L;B=P;delta=v;m=1
        else:m+=1
    if L>35:return None,dict(reason='degree')
    D=C[:L+1][::-1]
    assert len(D)==L+1 and D[-1]==1
    N=key_bm(t,D)
    solve_ops=dict(COUNT)
    roots=[x for x in range(FIELD)if not evalp(D,x)]
    if len(roots)!=L or b in roots:return None,dict(reason='root support')
    di=deriv(D);A={}
    for x in roots:
        a=mul(evalp(N,x),inv(evalp(di,x)))
        if not a:return None,dict(reason='zero')
        A[x]=a
    if moments(A)!=t:return None,dict(reason='moment mismatch')
    return {x^b:mul(a,inv(x^b))for x,a in A.items()},dict(loc_degree=L,solve_ops=solve_ops,**COUNT)
def key_bm(t,D):
    # polynomial part D times Laurent series; no U modulus.
    w=len(D)-1
    return trim([xor(mul(t[k],D[j+k+1])for k in range(w-j))for j in range(w)])
def canonical(e,b):
    A={x^b:mul(e[x],x)for x in e}
    return A,moments(A)
def main():
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'shtuka-r11/algebra'))
    import guard_r10 as R
    rng=random.Random(12190841)
    cases=[]
    for w in range(36):
        for lane in range(3):
            E=dict(zip(rng.sample(range(1,FIELD),w),[rng.randrange(1,FIELD)for _ in range(w)]))
            cases.append(('fresh_weight',E))
    for f,e in R.scope['generate'](12190842):
        cases.append(('adversarial:'+f,{R.ANTI[j]:v for j,v in e.items()}))
    rows=[];start=time.time()
    for i,(fam,E)in enumerate(cases):
        for b in sorted({0,1,(next(iter(E))if E else 7),rng.randrange(FIELD)}):
            A,t=canonical(E,b)
            assert shift(canonical(E,0)[1],b)==t
            a,ar=decode(t,b)
            assert a==E,(fam,i,b,ar)
            c,cr=bm(t,b);assert c==E,(fam,i,b,cr)
            rows.append(dict(case=i,family=fam,weight=len(E),shift=b,root_zero=0 in A,eea=ar,bm=cr))
            if len(rows)%100==0:print('passed',len(rows),flush=True)
    neg=[]
    # Algebraically valid weights36/40, invalid x=b amplitudes, random corruptions.
    for i in range(72):
        b=rng.randrange(FIELD)
        if i<36:
            A={x:rng.randrange(1,FIELD)for x in rng.sample(range(FIELD),36+i%5)};t=moments(A)
        elif i<48:
            A={b:rng.randrange(1,FIELD)};t=moments(A)
        else:
            t=[rng.randrange(FIELD)for _ in range(70)]
        a,ar=decode(t,b);c,cr=bm(t,b)
        assert a is None and c is None,(i,a,c,ar,cr)
        neg.append(dict(i=i,eea=ar,bm=cr))
    hs=[r for r in rows if r['weight']==35]
    def mean(k,a):return sum(r[k]['solve_ops'].get(a,0)for r in hs)/len(hs)
    report=dict(schema='R12-amplitude-degree70-reference/v1',cases=len(cases),passed=len(rows),zero_root=sum(r['root_zero']for r in rows),negative_rejected=len(neg),weight35_cases=len(hs),degree70_coefficients=U,
      **{'mean_weight35_eea_nonzero_products':mean('eea','nonzero_products'),'mean_weight35_bm_nonzero_products':mean('bm','nonzero_products'),'mean_weight35_eea_inverses':mean('eea','inverses'),'mean_weight35_bm_inverses':mean('bm','inverses')},
      runtime_seconds=time.time()-start,rows=rows,negative=neg)
    p=Path(__file__).parent/'receipt.json';p.write_text(json.dumps(report,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in report.items()if k not in ('rows','negative','degree70_coefficients')},indent=2))
if __name__=='__main__':main()
