from subsets import *
def subspace_basis(xs):
    piv={}
    for x in xs:
        while x:
            k=x.bit_length()-1
            if k in piv:x^=piv[k]
            else:piv[k]=x;break
    return list(piv.values())
def contraction(p):
    cols=collections.defaultdict(int)
    for a,b,c in p:
        cols[(a,b)]^=1<<c;cols[(a,c)]^=1<<b;cols[(b,c)]^=1<<a
    return list(cols.values())
def allwedge(basis):
    vec=list(spans(basis)-{0})
    seen={}
    for f in itertools.combinations(vec,3):
        if len(spans(f))!=8:continue
        s=frozenset(cubics(f))
        seen[s]=f
    return seen
def spans(forms):
    out={0}
    for x in forms:out|={v^x for v in out}
    return out
def compress(p,basis):
    # basis spans support; choose pivot-coordinate linear map inverse by coordinate probes
    # Find bit indices for full-rank projection b -> F2^n, then invert projection.
    cols=[];inds=[]
    for i in range(max(b.bit_length() for b in basis)):
        c=sum(1<<j for j,b in enumerate(basis) if b>>i&1)
        if rank(cols+[c])>len(cols):cols.append(c);inds.append(i)
    assert len(inds)==len(basis)
    coords={}
    for i in range(1<<len(basis)):
        y=0
        for j,b in enumerate(basis):
            if i>>j&1:y^=b
        z=sum(1<<j for j,k in enumerate(inds) if y>>k&1)
        coords[z]=i
    # projecting ambient primal basis to coordinates on support
    mp={i:coords[1<<inds.index(i)]if i in inds else 0 for i in range(max(b.bit_length()for b in basis))}
    out=set()
    for t in p:out^=cubics([mp[v] for v in t])
    return out
def signature(p,n):
    # contraction by covectors with coefficients x; matrix of alternating 2-form
    hist=collections.Counter();r2=[]
    mats=[[0]*n for _ in range(n)]
    for a,b,c in p:
        for i,j,k in [(a,b,c),(b,a,c),(c,a,b)]:
            mats[i][j]^=1<<k;mats[i][k]^=1<<j
    prev=0;A=[0]*n
    for i in range(1,1<<n):
        x=i^(i>>1);j=(x^prev).bit_length()-1;prev=x
        A=[u^v for u,v in zip(A,mats[j])]
        r=rank(A);hist[r]+=1
        if r==2:r2.append(x)
    return hist,r2
def liftpoly(p,b):
    out=set()
    for t in p:out^=cubics([b[x]for x in t])
    return out
x=json.load(open('best/phase/subsets.json'))[-1]
forms=x['forms'];ps=[cubics(f) for f in forms]
ref,_=signature({(0,1,2),(3,4,5),(6,7,8)},9)
hist=collections.Counter();possible=[]
for t,r in x['possible']:
 if len(t)!=4:continue
 assert r==9
 p=set()
 for j in t:p^=ps[j]
 b=subspace_basis(contraction(p));c=compress(p,b);assert liftpoly(c,b)==p
 h,z=signature(c,9)
 hist[tuple(sorted(h.items()))]+=1
 if h==ref:possible.append(t)
print('direct sum expected',ref,'observed',hist,'possible',possible,flush=True)
json.dump({'expected':dict(ref),'observed':[[[list(a)for a in k],v]for k,v in hist.items()],'possible':possible},open('best/phase/quads.json','w'),indent=2)
