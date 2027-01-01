"""Reproduce the exact exterior-cubic rank obstruction for all literal groups."""
from pathlib import Path
import itertools,collections,json
from phase_rank import basis,coord,wedge,contraction,parse
P=Path(__file__).parent
tri=list(itertools.combinations(range(6),3))
D={}
for piv in itertools.combinations(range(6),3):
    free=[(i,j)for i,p in enumerate(piv)for j in range(p+1,6)if j not in piv]
    for bits in range(1<<len(free)):
        v=[1<<p for p in piv]
        for k,(i,j)in enumerate(free):
            if bits>>k&1:v[i]|=1<<j
        w=wedge(*v,tri)
        assert w and w not in D
        D[w]=v
assert len(D)==1395
# Constructed positive control: disjoint 3-planes have cubic support rank6
# and a decomposition into two forms.
test=wedge(1,2,4,tri)^wedge(8,16,32,tri)
assert contraction(test,6,tri)==6 and any(test^w in D for w in D)
triples=collections.Counter();quad=set()
for line in (P/'phase-groups.tsv').read_text().splitlines():
    pos,F=parse(line);B=basis([x for row in F for x in row]);r=len(B)
    tri=list(itertools.combinations(range(r),3));T=0
    for row in F:T^=wedge(*(coord(x,B)for x in row),tri)
    s=contraction(T,r,tri)
    if len(F)==3 and s<=6:
        assert r==6 and s==6
        triples[T]+=1
    elif len(F)==4 and s<=9:
        assert r==8 and s==8
        quad.add(T)
res={"planes":len(D),"triple_signatures":[{"tensor":T,"actual_groups":count,"decompositions":sum(T^w in D for w in D)}for T,count in sorted(triples.items())],
     "positive_control":True}
assert len(triples)==4 and sum(triples.values())==18 and all(row["decompositions"]==0 for row in res["triple_signatures"])
(P/'rank6-triple-result.json').write_text(json.dumps(res,sort_keys=True,indent=2))
assert len(quad)==43
(P/'rank8-signatures.txt').write_text('\n'.join(map(str,sorted(quad)))+'\n')
# rank8 positive 3-summand control.
t8=list(itertools.combinations(range(8),3))
positive=wedge(1,2,4,t8)^wedge(8,16,32,t8)^wedge(64,128,1,t8)
assert contraction(positive,8,t8)==8
(P/'rank8-positive-control.txt').write_text(str(positive)+'\n')
print(json.dumps(res))
