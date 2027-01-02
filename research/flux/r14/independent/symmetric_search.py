"""Finite exact exhaustive search only symmetric rank-one terms, not general rank."""
import itertools,json
n=4
vectors=[sum((1<<(i*n+j)) for i,j in itertools.product(range(n),repeat=2) if u>>i&1 and u>>j&1) for u in range(1,1<<n)]
target=[sum(1<<(i*n+j) for i,j in itertools.product(range(n),repeat=2) if i+j==k) for k in range(2*n-1)]
def solve(vv):
    basis={}
    for i,v in enumerate(vv):
        witness=1<<i
        while v:
            h=v.bit_length()-1
            if h in basis:v^=basis[h][0];witness^=basis[h][1]
            else:basis[h]=(v,witness);break
    ret=[]
    for v in target:
        witness=0
        while v:
            h=v.bit_length()-1
            if h not in basis:return None
            v^=basis[h][0];witness^=basis[h][1]
        ret.append(witness)
    return ret
res=[]
for k in (7,8,9):
    count=0;good=0;best=None
    for inds in itertools.combinations(range(len(vectors)),k):
        count+=1
        w=solve([vectors[i] for i in inds])
        if w is None:continue
        good+=1
        terms=[(inds[j]+1,sum(1<<l for l,x in enumerate(w) if x>>j&1)) for j in range(k)]
        cost=sum(2*(2*a.bit_count()+c.bit_count()-3) for a,c in terms if c)
        if best is None or cost<best[0]:best=(cost,terms)
    res.append({"rank":k,"tested":count,"valid":good,"best":best})
    if good:break
print(json.dumps(res,indent=2))
