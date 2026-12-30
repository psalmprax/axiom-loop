"""Small independent exhaustive binary-map control checks for arbitrary e<=3 module types."""
import itertools, json, math
def rank(cols):
    p={}
    for x in cols:
        while x:
            k=x.bit_length()-1
            if k in p:x^=p[k]
            else:p[k]=x;break
    return len(p)
def N(m):
    pos=0;d=[]
    for j in m:
        d += [1<<(pos+i+1) if i+1<j else 0 for i in range(j)]
        pos+=j
    return d
def apply(cols,x):
    y=0
    while x:
        k=(x&-x).bit_length()-1;y^=cols[k];x^=1<<k
    return y
def gl(m):return math.prod(2**m-2**i for i in range(m))
types=[tuple(j for j,k in zip(range(1,4),m) for _ in range(k)) for m in itertools.product(range(5),repeat=3) if sum((j+1)*k for j,k in enumerate(m))<=4]
results=[]; total=0; maps=0
for s,t in itertools.product(types,repeat=2):
    ns,nt=N(s),N(t); ds,dt=len(ns),len(nt)
    hom=iso=0
    for A in itertools.product(range(1<<dt),repeat=ds):
        total+=1
        if not all(apply(A,v)==apply(nt,a) for v,a in zip(ns,A)): continue
        hom+=1; maps+=1
        if ds==dt and rank(A)==ds:iso+=1
    expected=2**sum(min(i,j) for i in s for j in t)
    aut=2**(sum(min(i,j) for i in s for j in t)-sum(s.count(j)**2 for j in range(1,4)))*math.prod(gl(s.count(j)) for j in range(1,4)) if s==t else 0
    assert hom==expected,(s,t,hom,expected)
    assert iso==aut,(s,t,iso,aut)
    results.append(dict(source=s,target=t,hom=hom,isomorphisms=iso,binary_matrices=2**(ds*dt)))
# explicit underlying field-vector isomorphism changing N^2 rank
x,y=N((1,3)),N((2,2))
ranks=lambda M:[len(M),rank(M),rank([apply(M,v) for v in M])]
assert ranks(x)==[4,2,1] and ranks(y)==[4,2,0]
print(json.dumps(dict(type_pairs=len(results),binary_matrices_executed=total,typed_maps=maps,failed=0,rank_obstruction=[ranks(x),ranks(y)],pairs=results),indent=2))
