"""16B injective exact analytic-domain coverage; only stratified finite panel executed.
Primary: homogeneous joint Newton moments. Independent: 7 univariate diagonal
specializations, literal quadratic falling-factorial traces, full rational coefficients.
"""
from pathlib import Path
from fractions import Fraction
from math import factorial,comb,isqrt
from collections import Counter
import json,random,hashlib,time,gzip,sys
H=Path(__file__).parent
D=6;W=factorial(D)**2;START=16000000000;TRIPLES=2000*2000*1000;N=4*TRIPLES
FAC=[factorial(i) for i in range(D+1)]
S=[[0]*(D+1) for _ in range(D+1)];S[0][0]=1
for k in range(1,D+1):
    for i in range(1,k+1):S[k][i]=S[k-1][i-1]-(k-1)*S[k-1][i]
MON=[(k,l) for k in range(D+1) for l in range(D+1-k)]
# Scaled exact epsilon coefficient transform.
WEIGHTS={}
for k,l in MON:
    terms=[]
    for i in range(k+1):
        for j in range(l+1):
            if S[k][i] and S[l][j]:
                x=Fraction(W*FAC[i]*FAC[j]*S[k][i]*S[l][j],FAC[i+j]*FAC[k]*FAC[l])
                assert x.denominator==1;terms.append((i+j,i,int(x)))
    WEIGHTS[k,l]=terms

def poly_mul(a,b):
    z=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        if x:
            for j,y in enumerate(b):
                if y:z[i+j]+=x*y
    return z
def clip(a):return (a+[0]*(D+1))[:D+1]
# Projection T_x=T, T_y=T^t; per monomial scaled coefficient, integer table.
PROJ={}
for t in range(D+1):
    Q=[0]+[comb(t,k)if k<=t else 0 for k in range(1,D+1)]
    powers=[[1]+[0]*D]
    for j in range(1,D+1):powers.append(clip(poly_mul(powers[-1],Q)))
    PROJ[t]=[[(k,l,powers[l][n-k])for k,l in MON if n>=k and powers[l][n-k]]for n in range(D+1)]

def make(q,kind):
    a,z=divmod(q,2000*1000);b,h=divmod(z,1000);h+=1
    sx=2*a+h;sy=2*b+2
    xx=a*(a-1)//2+(a+h)*(a+h-1)//2
    yy=b*(b-1)//2+(b+2)*(b+1)//2
    aligned=a*b+(a+h)*(b+2)
    xy=aligned+(-2*h if kind==1 else W if kind==2 else 1 if kind==3 else 0)
    return (a,b,h,sx,sy,xx,yy,xy)

def primary(v):
    a,b,h,sx,sy,xx,yy,xy=v
    p1=[sy,sx];qyy=(sy*sy-(2*yy+sy))//2;qxx=(sx*sx-(2*xx+sx))//2;qxy=sx*sy-xy
    E2=[qyy,qxy,qxx]
    P=[[2],p1]
    for n in range(2,D+1):
        x=poly_mul(p1,P[-1]);y=poly_mul(E2,P[-2]);P.append([u-w for u,w in zip(x,y)])
    C={(k,l):sum(x*P[n][i] for n,i,x in WEIGHTS[k,l])for k,l in MON}
    assert [C[k,l]for k,l in [(0,0),(1,0),(0,1),(2,0),(0,2),(1,1)]]==[2*W,sx*W,sy*W,xx*W,yy*W,xy*W]
    return C

def oracle(v,C):
    # Determine actual joint line pairing independently from given axis marginal data;
    # reconstruct axis roots from discriminants, no use of generator's a,b,h.
    _,_,_,sx,sy,xx,yy,xy=v
    qx=(sx*sx-(2*xx+sx))//2;qy=(sy*sy-(2*yy+sy))//2
    dx=sx*sx-4*qx;dy=sy*sy-4*qy;gx=isqrt(dx);gy=isqrt(dy)
    assert gx*gx==dx and gy*gy==dy and(sx-gx)%2==0 and(sy-gy)%2==0
    x1=(sx-gx)//2;x2=(sx+gx)//2;y1=(sy-gy)//2;y2=(sy+gy)//2
    pairings={x1*y1+x2*y2,x1*y2+x2*y1}
    split=xy in pairings;cmp=0;bad3projection=0
    for t,table in PROJ.items():
        s=sx+t*sy;p2=(2*xx+sx)+2*t*xy+t*t*(2*yy+sy)
        q=(s*s-p2)//2;assert 2*q==s*s-p2
        # Literal trace in Q[Y]/(Y²-sY+q), falling factorial recurrence.
        a,b=1,0;first=0
        for n in range(1,D+1):
            a,b=-q*b-(n-1)*a,a+(s-(n-1))*b
            tr=2*a+s*b
            proj=sum(C[k,l]*c for k,l,c in table[n])
            assert proj*FAC[n]==tr*W,(v,t,n,proj,tr)
            if tr%FAC[n] and not first:first=n
            cmp+=1
        if first and first<=3:bad3projection+=1
    return split,cmp,bad3projection

def evaluate(q,kind):
    v=make(q,kind);C=primary(v);split,checks,bad3=oracle(v,C)
    nonint=[(i+j,i,j,c)for (i,j),c in C.items()if c%W];first=min(nonint,default=None)
    if kind<2:
        assert split and first is None
        status='pass'
    elif kind==2:
        assert not split and first is None
        status='counterexample'
    else:
        assert not split and first is not None and first[0]==3
        assert C[1,2]%W==W//2
        # All seven projections through degree3 integral when h even;
        # when odd some integer slope exposes the failure.
        assert (bad3==0)==(v[2]%2==0)
        status='refused'
    return v,C,status,first,checks,bad3

def run(samples=40000):
    rng=random.Random(3012320607);begin=time.monotonic();counts=Counter();fam=Counter();stats=Counter();sha=hashlib.sha256();witness=[];ledgers=[]
    for kind in range(4):
        # Domain boundaries and deterministic distinct random triples per class.
        forced={((a*2000+b)*1000+(h-1))for a in (0,1,1998,1999)for b in (0,1,1998,1999)for h in (1,2,999,1000)}
        chosen=set(forced)
        while len(chosen)<samples:chosen.add(rng.randrange(TRIPLES))
        chosen=sorted(chosen);bsha=hashlib.sha256();bc=Counter()
        for q in chosen:
            v,C,status,first,checks,bad3=evaluate(q,kind);id=START+4*q+kind
            row={'id':id,'input':{'rank':2,'variables':2,'horizon_total_degree':D,'infinite':True,
                'coefficients':list(v[3:])},'status':status,'first_nonintegral':None if first is None else list(first[:3])+[str(Fraction(first[3],W))],
                'coeff_scaled':[C[m]for m in MON]}
            payload=(json.dumps(row,separators=(',',':'))+'\n').encode();sha.update(payload);bsha.update(payload)
            counts[status]+=1;bc[status]+=1;fam[kind]+=1
            stats['exact_diagonal_trace_comparisons']+=checks
            stats['joint_coefficients_checked']+=len(MON)
            stats['axis_pairing_checks']+=1
            if kind==3 and v[2]%2==0:stats['joint_refused_all_seven_finite_degree3_projections_integral']+=1
            if q in forced:witness.append(row)
        ledgers.append({'family':kind,'sample_size':len(chosen),'counts':dict(bc),'sample_digest_sha256':bsha.hexdigest(),
                        'first_id':START+4*chosen[0]+kind,'last_id':START+4*chosen[-1]+kind})
        print('executed',sum(counts.values()),'of',4*samples,'family',kind,'seconds',round(time.monotonic()-begin,2),flush=True)
    total=4*samples;assert sum(counts.values())==total
    summary={'analytic_domain':{'first_id':START,'last_id':START+N-1,'distinct_inputs':N,'counts':{'pass':2*TRIPLES,'refused':TRIPLES,'counterexample':TRIPLES},
                 'families':[TRIPLES]*4,'joint_refused_but_all_integer_degree3_projections_integral':TRIPLES//2,
                 'basis':'exact injective domain and theorem; not individually executed'},
             'executed_adversarial_panel':{'cases':total,'families':dict(fam),'counts':dict(counts),**stats,'sample_digest_sha256':sha.hexdigest(),'errors':0,'seconds':time.monotonic()-begin},
             'monomial_order':MON,'scale':W}
    (H/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (H/'sample-ledger.json').write_text(json.dumps(ledgers,indent=2)+'\n')
    (H/'witnesses.json').write_text(json.dumps(witness,separators=(',',':'))+'\n')
    print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':run(int(sys.argv[1])if len(sys.argv)>1 else 40000)
