"""Frozen-policy evaluation with compiled exact bucket schedules and shared latent subgraphs.
No arithmetic answer labels imported here. Same greedy scope order/cap and fallback semantics as R7.
"""
from functools import lru_cache
import numpy as np
from axiom_gtc.r38_dependency_geometry import cost,descendants,OPS
CAP=32768
I=np.eye(8)
@lru_cache(maxsize=16384)
def compile_graph(e):
    nodes=[x for x in descendants(e) if x[0] in OPS]; ids={x:i for i,x in enumerate(nodes)}
    if not nodes:return (),(),0,False
    factors=[];initial=[];schedule=[];peak=0
    for node in nodes:
        _,l,r=node; idx=ids[node];scope=tuple(sorted(set([ids[x] for x in (l,r) if x in ids]+[idx])))
        peak=max(peak,8**len(scope));initial.append((node,scope));factors.append(scope)
    pending=set(ids.values())-{ids[e]}
    while pending and peak<=CAP:
        def union(i):return tuple(sorted(set().union(*(s for s in factors if i in s))))
        i=min(pending,key=lambda i:(len(union(i)),i));u=union(i);peak=max(peak,8**len(u));group=tuple(j for j,s in enumerate(factors) if i in s)
        out=tuple(z for z in u if z!=i);schedule.append((group,u,out))
        factors=[s for j,s in enumerate(factors) if j not in group]+[out];pending.remove(i)
    return tuple(initial),tuple(schedule),peak,peak>CAP
class Evaluator:
    def __init__(self,x,kmap):
        self.x=np.asarray(x,dtype=np.int64);self.kmap=kmap;self.cache={};self.tree_cache={};self.factors={};self.n= len(self.x);self.calls=0;self.tree_ops=0;self.exact_steps=0;self.factor_hits=0
    def value(self,e):return self.x[:,e[1]] if e[0]=='v' else np.full(self.n,e[1],dtype=np.int64)
    def key(self,e,s):return (e,s if any(t[0]=='x' for t in descendants(e)) else '-')
    def tree(self,e,s):
        key=self.key(e,s)
        if key in self.tree_cache:return self.tree_cache[key]
        if e[0] not in OPS:p=I[self.value(e)]
        else:
            k=self.kmap[s][OPS.index(e[0])];a,b=e[1:];l=self.tree(a,s);r=self.tree(b,s)
            if a[0] not in OPS:p=np.einsum('bi,bik->bk',r,k[self.value(a)])
            elif b[0] not in OPS:p=np.einsum('bi,bik->bk',l,k[:,self.value(b),:].transpose(1,0,2))
            else:p=np.einsum('bi,bj,ijk->bk',l,r,k,optimize=True)
            self.tree_ops+=1
        self.tree_cache[key]=p;return p
    def initial(self,node,scope,ids,s):
        _,l,r=node
        def tok(x):return ('axis',scope.index(ids[x])) if x in ids else x
        a,b,z=tok(l),tok(r),tok(node);style=s if node[0]=='x' else '-';key=(node[0],a,b,z,style,len(scope))
        if key in self.factors:self.factor_hits+=1;return self.factors[key]
        nd=len(scope)
        def ix(t):
            if t[0]=='axis':shape=[1]*(nd+1);shape[t[1]+1]=8;return np.arange(8).reshape(shape)
            return self.value(t).reshape((self.n,)+(1,)*nd)
        v=np.broadcast_to(self.kmap[s][OPS.index(node[0])][ix(a),ix(b),ix(z)],(self.n,)+(8,)*nd)
        self.factors[key]=v;return v
    def run(self,e,s):
        key=self.key(e,s)
        if key in self.cache:return self.cache[key]
        self.calls+=1
        if e[0] not in OPS:p=I[self.value(e)];fallback=False;peak=0
        else:
            first,sched,peak,fallback=compile_graph(e)
            if fallback:p=self.tree(e,s);peak=0
            else:
                ids={node:i for i,(node,_) in enumerate(first)}
                factors=[(scope,self.initial(node,scope,ids,s)) for node,scope in first]
                for group,u,out_scope in sched:
                    labels={i:j+1 for j,i in enumerate(u)};args=[]
                    for j in group:
                        scope,v=factors[j];args.extend((v,[0]+[labels[i] for i in scope]))
                    args.append([0]+[labels[i] for i in out_scope]);p=np.einsum(*args,optimize=False)
                    factors=[f for j,f in enumerate(factors) if j not in group]+[(out_scope,p)];self.exact_steps+=1
                assert all(len(s0)<=1 for s0,_ in factors)
                p=np.ones((self.n,8))
                for ss,v in factors:p*=v.reshape(self.n,8 if ss else 1)
        assert np.isfinite(p).all() and np.max(np.abs(p.sum(1)-1))<1e-10
        self.cache[key]=(p,int(fallback),peak);return self.cache[key]
