"""Fixed 840-bit canonical degree35 representation for every legal weight.
Exact algebraic contract only, not a native synthesis/closing implementation.
"""
from pathlib import Path
import pivot_free as F
import packed_laurent as L
import random,json,time
U=F.divrem(F.U,F.q(18))[0]
assert len(U)==69
M=json.loads((Path(__file__).resolve().parents[2]/'shtuka-r11/mask/actual-coefficients.json').read_text())['public_m']
PFACT=[]
for c in range(2048,4096):
    q=[c,1,1]
    if F.gcd(q,U)!=[1] or F.gcd(q,M)!=[1] or any(F.evalp(q,x)==0 for x in range(F.FIELD)):continue
    PFACT.append(q)
    if len(PFACT)==17:break
assert len({tuple(q)for q in PFACT})==17
assert all(F.evalp(q,x)for q in PFACT for x in range(F.FIELD))
assert all(F.gcd(q,U)==[1]for q in PFACT)
def padding(w,b):
    d=35-w;P=[1]
    for q in PFACT[:d//2]:P=F.product(P,q)
    if d&1:P=F.product(P,[b,1])
    assert len(P)==d+1 and F.gcd(P,F.deriv(P))==[1]
    return P
def encode(t,b):
    p,ds=L.encode(t);assert p is not None
    numer,D=L.rational(p);w=len(D)-1
    N=F.divrem(F.product(numer,U),D)[1] if w else []
    P=padding(w,b)
    assert F.gcd(D,P)==[1] and F.gcd(P,U)==[1] and F.gcd(P,M)==[1]
    X=F.product(P,N);Y=F.product(P,D)
    assert len(Y)==36 and Y[-1]==1 and len(X)<=35 and F.gcd(Y,F.deriv(Y))==[1]
    packed=(Y[:-1]+X+[0]*(35-len(X)))
    assert len(packed)==70
    return packed,w
def recover(packed,b):
    if len(packed)!=70:return None
    Y=packed[:35]+[1];X=F.trim(packed[35:])
    if F.gcd(Y,F.deriv(Y))!=[1]:return None
    P=F.gcd(X,Y)
    N,r=F.divrem(X,P);D,s=F.divrem(Y,P)
    if r or s:return None
    w=len(D)-1
    if P!=padding(w,b):return None
    roots=[y for y in range(F.FIELD)if F.evalp(Y,y)==0]
    Dp=F.deriv(Y);A={}
    for y in roots:
        if y==b:continue
        d=F.evalp(Dp,y)
        if not d:return None
        a=F.mul(F.evalp(X,y),F.inv(F.mul(F.evalp(U,y),d)))
        if not a:return None
        A[y]=a
    if len(A)!=w:return None
    # Inverse of canonical packing is exact on its admitted domain.
    t=F.moments(A);E={y^b:F.mul(a,F.inv(y^b))for y,a in A.items()}
    new,_=encode(t,b)
    if new!=packed:return None
    return E,t
def main():
    rng=random.Random(12190961);rows=[];bad=0;begin=time.time()
    for w in range(36):
        for lane in range(4):
            E=dict(zip(rng.sample(range(1,F.FIELD),w),[rng.randrange(1,F.FIELD)for _ in range(w)]))
            b=[0,1,next(iter(E),5),rng.randrange(F.FIELD)][lane]
            A,t=F.canonical(E,b);p,q=encode(t,b);result=recover(p,b)
            assert result==(E,t)and q==w
            # independent literal true-support phase mask check
            M={x:rng.randrange(F.FIELD)for x in E}
            phase=sum((M[x]&E[x]).bit_count()for x in E)%2
            assert phase==sum((M[x]&result[0][x]).bit_count()for x in result[0])%2
            rows.append(dict(w=w,b=b,zero_root=0 in A,padding_degree=35-w,phase=phase,packed=p))
            if w<=33:
                # Corrupt common-factor contract; exact canonical checker refuses.
                z=p[:];z[35]^=1
                assert recover(z,b) is None;bad+=1
        if w%5==0:print('passed weights',w,flush=True)
    rep=dict(cases=len(rows),all_weights=36,zero_roots=sum(r['zero_root']for r in rows),negative_controls=bad,width_words=70,width_bits=840,degree=35,runtime_seconds=time.time()-begin,rows=rows)
    (Path(__file__).parent/'padded-receipt.json').write_text(json.dumps(rep,separators=(',',':'))+'\n')
    print({k:v for k,v in rep.items()if k!='rows'})
if __name__=='__main__':main()
