"""Discover bipartite covector geometry from a factored commuting quadratic
tensor. No left/right labels are provided. Relations a+b=c imply same
side for actual direct-sum field factors; product edges imply opposite sides.
Finite orientation budget is explicit, failure is a refusal.
"""
from collections import defaultdict,deque
from .charts import Basis,combine
from .field_geometry import discover_tensor
from .algebra_geometry import discover_product_algebra
def split_factors(terms,n,limit=4096):
    vals=sorted({v for a,b,w,*_ in terms for v in (a,b)if v})
    ix={v:i for i,v in enumerate(vals)};parent=list(range(len(vals)))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(a,b):
        x,y=root(a),root(b)
        if x!=y:parent[y]=x
    for i,a in enumerate(vals):
        for j in range(i+1,len(vals)):
            z=a^vals[j]
            if z in ix:
                union(i,j);union(i,ix[z])
    comps=defaultdict(list)
    for i,a in enumerate(vals):comps[root(i)].append(a)
    for v in comps.values():
        if len(Basis(v))>n:return [],dict(reason="relation component exceeds side rank")
    adj=defaultdict(set)
    for a,b,w,*_ in terms:
        if not a or not b:continue
        i,j=root(ix[a]),root(ix[b])
        if i==j:return [],dict(reason="contradictory factor relation")
        adj[i].add(j);adj[j].add(i)
    groups=[];colour={}
    for c in comps:
        if c in colour:continue
        colour[c]=0;queue=[c];sides=[[],[]]
        for x in queue:
            sides[colour[x]]+=comps[x]
            for y in adj[x]:
                if y in colour:
                    if colour[y]==colour[x]:return [],dict(reason="nonbipartite factor graph")
                else:colour[y]=1-colour[x];queue.append(y)
        groups.append(sides)
    groups.sort(key=lambda g:-len(g[0]+g[1]))
    solutions=[];visits=0
    def visit(i,L,R):
        nonlocal visits
        if visits>=limit:return
        visits+=1
        if len(Basis(L))>n or len(Basis(R))>n:return
        if i==len(groups):
            if len(Basis(L))==len(Basis(R))==n and len(Basis(L+R))==2*n:solutions.append((tuple(L),tuple(R)))
            return
        a,b=groups[i]
        visit(i+1,L+a,R+b)
        if i:visit(i+1,L+b,R+a)
    visit(0,[],[])
    return solutions,dict(components=len(comps),graph_components=len(groups),orientation_nodes=visits,solutions=len(solutions),limit=limit)

def _basis(v):
    B=Basis();out=[]
    for a in v:
        if B.add(a):out.append(a)
    return out

def recover_quadratic(terms,n,limit=4096):
    # Input constant terms are affine corrections, kept separately.
    splits,metrics=split_factors(terms,n,limit)
    best=None
    for l,r in splits:
        L,R=_basis(l),_basis(r);LB,RB=Basis(L),Basis(R)
        table=[[0]*n for _ in range(n)]
        ok=True
        for a,b,w,*_ in terms:
            if not a or not b:continue
            u,am=LB.reduce(a);v,bm=RB.reduce(b)
            if u or v:
                u,am=LB.reduce(b);v,bm=RB.reduce(a)
            if u or v:ok=False;break
            for i in range(n):
                if am>>i&1:
                    for j in range(n):
                        if bm>>j&1:table[i][j]^=w
        if not ok:continue
        d=discover_tensor(table)
        if not d['recognized']:
            d=discover_product_algebra(table)
            if d is None:continue
        out=[(combine(L,a),combine(R,b),w)for a,b,w in d['terms']]
        if not verify_quadratic(terms,out,2*n):raise AssertionError("tensor chart reconstruction")
        if best is None or len(out)<best['rank']:best=dict(rank=len(out),terms=out,left=L,right=R,field=d,metrics=metrics)
        # Exact construction found. Other splits may provide cheaper parity
        # maps but do not change this bounded rank comparison.
        if len(out)<=len(terms):break
    return best,metrics

def verify_quadratic(old,new,n):
    """Compare every quadratic polar coefficient and diagonal coefficient
    of the homogeneous product map. Affine offsets are excluded here and
    must be handled independently by a circuit emitter."""
    def coeff(ts):
        p={}
        for a,b,w,*_ in ts:
            for i in range(n):
                if a>>i&1:
                    for j in range(n):
                        if b>>j&1:
                            k=(min(i,j),max(i,j));p[k]=p.get(k,0)^w
        return {k:w for k,w in p.items()if w}
    return coeff(old)==coeff(new)
