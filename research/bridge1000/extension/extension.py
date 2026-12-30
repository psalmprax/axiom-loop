"""Exact square-zero relative lambda lift test; 160 disjoint cases IDs0..159."""
from fractions import Fraction as F
import random,json,time
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
P0={};ONE={(0,0):F(1)};Y={(0,1):F(1)}
def mon(e,j,c=1):return {(e,j):F(c)}if c else {}
def add(a,b):
    z=a.copy()
    for k,v in b.items():
        w=z.get(k,0)+v
        if w:z[k]=w
        else:z.pop(k,None)
    return z
def scale(a,c):return {k:v*c for k,v in a.items()if v*c}
def prod(a,b):
    z={}
    for (e,j),v in a.items():
        for (f,k),w in b.items():
            u=(e+f,j+k);z[u]=z.get(u,0)+v*w
    return {k:v for k,v in z.items()if v}
def shift(a,e):return {(k+e,j):v for(k,j),v in a.items()}
def dickson(n,d):
    A=scale(ONE,2);B=Y;Ap={};Bp={}
    if n==0:return A,Ap
    for _ in range(2,n+1):
        C=add(prod(Y,B),scale(shift(A,d),-1))
        Cp=add(add(prod(Y,Bp),scale(A,-1)),scale(shift(Ap,d),-1))
        A,B,Ap,Bp=B,C,Bp,Cp
    return B,Bp
def mm(A,B):return [[sum(x*y for x,y in zip(r,c))for c in zip(*B)]for r in A]
def mv(A,v):return [sum(a*b for a,b in zip(r,v))for r in A]
I=[[1,0],[0,1]]
def mp(A,k):
    z=I
    for _ in range(k):z=mm(z,A)
    return z
def radd(a,b):return add(a[0],b[0]),tuple(add(x,y)for x,y in zip(a[1],b[1]))
def rscale(a,c):return scale(a[0],c),tuple(scale(x,c)for x in a[1])
def rmul(a,b):
    P,G=a;Q,H=b
    return prod(P,Q),tuple(add(prod(P,h),prod(Q,g))for g,h in zip(G,H))
def powers(a,n):
    out=[(ONE,({},{}))]
    for _ in range(n):out.append(rmul(out[-1],a))
    return out
def shift_r(a,e):return shift(a[0],e),tuple(shift(x,e)for x in a[1])
def Cmap(c,p):
    return c['C2']if p==2 else c.get('odd_matrices',{}).get(str(p),mp(c['A'],(p-1)//2))
def compose(c,p,Fp,Fq):
    # Literal apply Psi_p to entire square-zero polynomial F_q:
    # t^e -> t^(pe), y -> F_p, epsilon_j -> p C_p epsilon_j t^(r(p-1)).
    # Multiplication explicitly kills M²; no formula for derivative/solution used.
    P,G=Fq;mx=max([j for z in(P,*G)for e,j in z]or[0]);pw=powers(Fp,mx);out=({},({},{}))
    for (e,j),v in P.items():out=radd(out,rscale(shift_r(pw[j],p*e),v))
    A=Cmap(c,p)
    for k,Q in enumerate(G):
        for(e,j),v in Q.items():
            x=shift(pw[j][0],p*e+c['r']*(p-1))
            out=radd(out,({},tuple(scale(x,p*A[i][k]*v)for i in range(2))))
    return out
def residual(c,p,Fp,q,Fq):return radd(compose(c,p,Fp,Fq),rscale(compose(c,q,Fq,Fp),-1))
def asvec(a):
    assert not a[0],('base residual',a[0])
    return {(i,e,j):v for i,z in enumerate(a[1])for(e,j),v in z.items()if v}
def vecsub(a,b,c=1):
    z=a.copy()
    for k,v in b.items():
        w=z.get(k,0)-c*v
        if w:z[k]=w
        else:z.pop(k,None)
    return z
def solve_columns(cols,target):
    # Sparse fraction elimination independent of closed-form classification.
    # Each basis vector is a coefficient vector of the literal composition residual.
    basis={};dependent=0
    for i,v in enumerate(cols):
        v=v.copy();coef={i:F(1)}
        while v:
            k=max(v)
            if k not in basis:break
            x=v[k];b,c=basis[k];v=vecsub(v,b,x);coef=vecsub(coef,c,x)
        if not v:dependent+=1;continue
        k=max(v);s=1/v[k];basis[k]=({a:b*s for a,b in v.items()},{a:b*s for a,b in coef.items()})
    ans={};v=target.copy()
    while v:
        k=max(v)
        if k not in basis:return None,len(basis),dependent
        x=v[k];b,c=basis[k];v=vecsub(v,b,x);ans=vecsub(ans,c,-x)
    return ans,len(basis),dependent
def f2(c):
    return add(mon(0,2),mon(c['d'],0,-2)),tuple(mon(c['s'],0,-2*v)for v in c['v'])
def formula(c,q):
    d,s,r=c['d'],c['s'],c['r'];P,Pd=dickson(q,d)
    v=c['v'];B=mv(Cmap(c,q),v)
    # Bq(m)=q A_q v * t^(r(q-1)+q s)
    G=[];coeff=[]
    for a,b in zip(v,B):
        cterm=add(mon(r*(q-1)+q*s-q*d,0,F(q*b,2)),mon(s-d,0,-F(q*a,2)))
        g=add(scale(shift(Pd,s),a),prod(P,cterm))
        G.append(g);coeff.append(cterm)
    return (P,tuple(G)),coeff
def membership(c,coeff,q):
    # Whole G membership and Frobenius q divisibility, plus c ideal interpretation.
    integral=all(v.denominator==1 for z in coeff for v in z.values())
    support=all(e>=0 for z in coeff for(e,j)in z)if c['base']=='polynomial'else True
    return integral,support
def independent_solve(c,q):
    # Broad homogeneous exponent basis, including both semilinear and m weights.
    # Theorem globally bounds degree<=q; literal solver checks rational candidate
    # without using derivative formula. In mismatch cases q3 proof supplies global refusal.
    P,_=dickson(q,c['d']);A=f2(c);base=(P,({},{}));r0=asvec(residual(c,2,A,q,base))
    offsets={-c['r'],c['s']-c['d'],c['r']*(q-1)+q*c['s']-q*c['d']}
    terms=[]
    for j in range(q+1):
        for e0 in offsets:
            k=(q-j)*c['d']
            if k%2==0:
                e=e0+k//2
                for i in range(2):terms.append((i,e,j))
    terms=sorted(set(terms));cols=[]
    for i,e,j in terms:
        G=[{},{}];G[i]=mon(e,j)
        r=asvec(residual(c,2,A,q,(P,tuple(G))))
        cols.append(vecsub(r,r0))
    ans,rank,dep=solve_columns(cols,{k:-v for k,v in r0.items()})
    if ans is None:return None,rank,len(terms),dep
    G=[{},{}]
    for k,v in ans.items():
        i,e,j=terms[k]
        if v:G[i][e,j]=v
    return (P,tuple(G)),rank,len(terms),dep
def serialize(p):return [[e,j,v.numerator,v.denominator]for(e,j),v in sorted(p.items())]
def serialize_r(x):return [serialize(x[0]),[serialize(g)for g in x[1]]]
def case_gen():
    rng=random.Random(92003117);seen=set()
    for i in range(160):
        # Distinct signed/positive module coefficients, deterministic.
        while True:
            if i<40:
                base='laurent';r=rng.randint(-3,3);s=rng.randint(-3,3);A=[[1,2*rng.randint(1,4)],[0,1]]
                v=[rng.choice([x for x in range(-9,10)if x]),rng.choice([x for x in range(-9,10)if x])];C2=I;d=r+s;kind='semilinear_valid'
            elif i<80:
                base='polynomial';r=rng.randrange(4);s=rng.randint(0,4);A=[[1,2*rng.randint(1,5)],[0,1]]
                v=[rng.choice([x for x in range(-12,13)if x]),0 if i%4==0 else rng.randint(1,11)];C2=I;d=r+s;kind='nonunit_ideal'
            elif i<120:
                base='laurent'if i<100 else 'polynomial';r=rng.randint(-3,3)if base=='laurent'else rng.randrange(3);s=rng.randint(-2,4)if base=='laurent'else rng.randrange(5)
                A=[[1,rng.choice([1,3,5,7])],[0,1]];v=[rng.randint(-10,10),rng.choice([1,3,5,7,9,11])];C2=I;d=r+s;kind='parity_obstruction'
            elif i<140:
                base='laurent'if i<130 else 'polynomial';r=rng.randint(-2,2)if base=='laurent'else rng.randrange(3);s=rng.randint(-3,3)if base=='laurent'else rng.randrange(1,5)
                A=[[1,2*rng.randrange(1,5)],[0,1]];v=[rng.randint(1,9),rng.randint(1,9)];C2=I;d=r+s+rng.choice([-1,1]);kind='eigen_obstruction'
            elif i<150:
                base='laurent';r=rng.randrange(3);s=rng.randrange(5);A=[[1,2],[0,1]];v=[rng.randrange(1,20),rng.randrange(1,20)];C2=I;d=r+s;kind='noncommuting_base'
            else:
                base='laurent'if i<155 else 'polynomial';r=rng.randint(-2,2)if base=='laurent'else rng.randrange(3);s=rng.randrange(5)
                A=[[rng.choice([1,3,5,7]),0],[0,rng.choice([1,3,5,7])]]
                v=[rng.randint(1,20),0 if i%2==0 else rng.randint(1,7)];C2=[[1,0],[0,0]];d=r+s;kind='singular_sigma2'
            c=dict(base=base,r=r,s=s,d=d,A=A,C2=C2,v=v,kind=kind)
            if kind=='noncommuting_base':c['odd_matrices']={'3':[[1,2],[0,1]],'5':[[1,0],[2,1]]}
            key=json.dumps(c,sort_keys=True)
            if key not in seen:seen.add(key);break
        yield i,c
def run_case(i,c):
    mats={q:Cmap(c,q)for q in (2,3,5,7)}
    comm=[(p,q)for p in mats for q in mats if p<q and mm(mats[p],mats[q])!=mm(mats[q],mats[p])]
    if comm:
        # Exact semilinear commutator on free basis: shared twist exponent r(pq−1).
        p,q=comm[0];L=mm(mats[p],mats[q]);R=mm(mats[q],mats[p]);assert L!=R
        diff=[[p*q*(a-b)for a,b in zip(x,y)]for x,y in zip(L,R)]
        return dict(id=i,input=c,status='refused',reason='base Adams maps noncommuting',witness=dict(primes=[p,q],matrix=diff,exponent=c['r']*(p*q-1)))
    eig=tuple(mv(c['C2'],c['v']))==tuple(c['v']) and c['r']+c['s']==c['d']
    rows=[];admitted=True;allF={2:f2(c)}
    if not eig:
        sol,rank,n,dep=independent_solve(c,3)
        assert sol is None,(i,c,sol)
        return dict(id=i,input=c,status='counterexample',reason='q3 forces eigencondition',independent=dict(rank=rank,unknowns=n,nullity=dep,inconsistent=True))
    for q in (3,5,7):
        pair,coeff=formula(c,q);P,G=pair;integral,support=membership(c,coeff,q)
        admitted &= integral and support
        assert residual(c,2,allF[2],q,pair)==({},({},{}))
        sol,rank,n,dep=independent_solve(c,q);assert sol==pair and rank==n and dep==0,(i,q,rank,n,dep)
        if integral and support:assert all(v.denominator==1 and v.numerator%q==0 and (e>=0 or c['base']=='laurent')for z in G for(e,j),v in z.items())
        allF[q]=pair
        rows.append(dict(prime=q,integral=integral,support_ok=support,independent_rank=rank,independent_unknowns=n,coeff=[serialize(z)for z in coeff],literal_map=serialize_r(pair)))
    for p,q in ((3,5),(3,7),(5,7)):assert residual(c,p,allF[p],q,allF[q])==({},({},{}))
    # Stronger full odd-prime family, not just finite panel: A^((q−1)/2).
    # If Av-v even, all powers preserve v mod2; polynomial r>0 forces Av=v.
    av=mv(c['A'],c['v'])
    all_family=all((a-b)%2==0 for a,b in zip(av,c['v'])) and(c['base']=='laurent'or c['r']==0 or av==c['v'])
    assert all_family==admitted==(rows[0]['integral'] and rows[0]['support_ok'])
    # High-degree perturbations including killed sigma2 coefficient directions.
    high_controls=0
    P,G=allF[3]
    for i2 in range(2):
        J=list(G);J[i2]=add(J[i2],mon(c['s'],8))
        assert residual(c,2,allF[2],3,(P,tuple(J)))!=({},({},{}))
        high_controls+=1
    extra=0
    if admitted:
        for p2 in (11,13):
            extraF,extraC=formula(c,p2);assert all(membership(c,extraC,p2))
            assert residual(c,2,allF[2],p2,extraF)==({},({},{}))
            assert residual(c,3,allF[3],p2,extraF)==({},({},{}))
            extra+=1
    return dict(id=i,input=c,status='pass'if admitted else 'counterexample',reason='all odd prime family formula verified'if admitted else 'integral parity/monomial ideal obstruction',maps=rows,
                independent_pair_commutation=3,full_family_proof=all_family,high_degree_negative_controls=high_controls,extra_prime_literal_checks=extra)
def main():
    rows=[];cnt=Counter();start=time.time()
    for i,c in case_gen():
        row=run_case(i,c);rows.append(row);cnt[row['status']]+=1
        if i%10==0:print(i,dict(cnt),time.time()-start,flush=True)
    assert [r['id']for r in rows]==list(range(160))
    (ROOT/'cases.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
    print(dict(cnt),time.time()-start,flush=True)
if __name__=='__main__':main()
