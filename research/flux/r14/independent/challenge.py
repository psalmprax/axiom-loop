import functools,itertools,collections,json,math,random
def school(n):return tuple((1<<i,1<<j,1<<(i+j)) for i in range(n) for j in range(n))
def normalized(terms,n):
    d=collections.defaultdict(int);im=(1<<n)-1;om=(1<<(2*n-1))-1
    for a,b,c in terms:
        a&=im;b&=im;c&=om
        if a and b and c:d[a,b]^=c
    return tuple((a,b,c) for (a,b),c in sorted(d.items()) if c)
def spread(x,places,m):
    return sum(x<<(i*m) for i in places)
# Pair selection and output block offsets from characteristic-2 product identities.
TWO=[((0,),(0,1)),((1,),(1,2)),((0,1),(1,))]
THREE=[((0,),(0,1,2)),((1,),(1,2,3)),((2,),(2,3,4)),((0,1),(1,)),((0,2),(2,)),((1,2),(3,))]
def lift(n,k,child):
    m=(n+k-1)//k
    terms=[]
    for src,dst in TWO if k==2 else THREE:
        for a,b,c in child:
            out=0
            for j in dst:out^=c<<(j*m)
            terms.append((spread(a,src,m),spread(b,src,m),out))
    return normalized(terms,n)
def cost(ts):return len(ts),sum(2*(a.bit_count()+b.bit_count()+c.bit_count()-3) for a,b,c in ts)
@functools.lru_cache(None)
def build(n,policy):
    if n==1:return school(n)
    if policy=="school":return school(n)
    opts=[school(n)] if policy=="mixed" else []
    for k in ((2,3) if policy=="mixed" else (2,) if policy=="karatsuba" else (3,)):
        m=(n+k-1)//k
        opts.append(lift(n,k,build(m,policy)))
    return min(opts,key=cost)
def compile_terms(ts,n):
    gates=[]
    for a,b,c in ts:
        aa=[i for i in range(n) if a>>i&1];bb=[i+n for i in range(n) if b>>i&1];cc=[i+2*n for i in range(2*n-1) if c>>i&1]
        pre=[(i,aa[0]) for i in aa[1:]]+[(i,bb[0]) for i in bb[1:]]+[(cc[0],i) for i in cc[1:]]
        gates+=pre+[(aa[0],bb[0],cc[0])]+pre[::-1]
    return gates
def execute(gates,v):
    for g in gates:
        if len(g)==2:
            if v>>g[0]&1:v^=1<<g[1]
        else:
            if v>>g[0]&1 and v>>g[1]&1:v^=1<<g[2]
    return v
def product(a,b,n):
    v=0
    for i in range(n):
        if a>>i&1:v^=b<<i
    return v
def check_terms(ts,n):
    # All coefficient basis pairs exactly verify bilinearity; independent schoolbook.
    for i in range(n):
        for j in range(n):
            got=0
            for a,b,c in ts:
                if a>>i&1 and b>>j&1:got^=c
            assert got==1<<(i+j)
def verify(n,ts):
    g=compile_terms(ts,n);cases=0
    # All computational basis states for n<=4; all inputs and zero target plus
    # each target basis direction otherwise, since circuit acts as target XOR affine.
    targets=range(1<<(2*n-1)) if n<=4 else [0]+[1<<i for i in range(2*n-1)]
    for a,b in itertools.product(range(1<<n),repeat=2):
        base=a|(b<<n);p=product(a,b,n)
        for t in targets:
            v=base|(t<<(2*n));expected=base|((t^p)<<(2*n));assert execute(g,v)==expected
            cases+=1
    return cases
res={"metrics":{},"basis_replays":{},"rank_one_hankel":{}}
for n in (1,2,3,4,5,6,7,8,9,12,16,27):
    res["metrics"][n]={"griesmer":sum((n+(1<<j)-1)//(1<<j) for j in range(n))}
    for pol in ("school","karatsuba","three","mixed"):
        ts=build(n,pol);check_terms(ts,n);a,b=cost(ts);res["metrics"][n][pol]={"ccx":a,"cnot":b,"scratch":0}
        if n<=6 and pol in ("mixed",):res["basis_replays"][n]=verify(n,ts)
for n in (2,3,4,5,6):
    v=[]
    for a in range(1,1<<n):
        for b in range(1,1<<n):
            coeff={}
            for i,j in itertools.product(range(n),repeat=2):
                k=i+j;x=(a>>i&1)*(b>>j&1)
                if k in coeff and coeff[k]!=x:break
                coeff[k]=x
            else:v.append([a,b])
    res["rank_one_hankel"][n]=v
# Coherent verification: arbitrary complex Gaussian-integer amplitudes mapped by gate permutation,
# phase factors all +1. Multiple arbitrary target states, dense n=3 superposition.
n=3;g=compile_terms(build(n,"mixed"),n);rng=random.Random(632818)
state={i:complex(rng.randrange(-3,4),rng.randrange(-3,4)) for i in range(1<<(4*n-1))}
observed={execute(g,i):a for i,a in state.items()}
ref={}
for i,a in state.items():
    u=i&7;v=i>>3&7;tar=i>>6
    ref[(i&63)|((tar^product(u,v,n))<<6)]=a
assert observed==ref
res["coherent_amplitudes_exact"]=len(state)
print(json.dumps(res,indent=2))
