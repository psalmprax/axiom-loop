"""Rigorous fault-sequence collapse for graphlike surface memory.

An actual minimum-cardinality correction has every contiguous correction-only
segment geodesic; collapse all possible geodesic connectors to their distance.
The failing logical trail yields an ordered sequence of DISTINCT fault edges
with total connector length <= number of faults. We overcount arbitrary
sequences (even repeats) through nonnegative weights. Genuine distinct fault
events require only all sequence edges present; upper bounded by product p.
"""
from collections import deque,Counter
from fractions import Fraction
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path
from graph_bound import make_circuit,graph_from_dem
from graph_tight import upper_decimal

S=10**18;DEN=1000
MAX=np.iinfo(np.int64).max

def checked_add(a,b):
    # Both are nonnegative arrays. Refuse rather than allowing int64 overflow.
    assert (a>=0).all() and (b>=0).all()
    assert int(a.max(initial=0))+int(b.max(initial=0))<=MAX
    return a+b

def matvec(M,x):
    degree=int(np.max(np.asarray(M.sum(axis=1)).ravel(),initial=0))
    assert degree*int(x.max(initial=0))<=MAX
    y=M@x;assert (y>=0).all()
    return y

def multi_dist(adj,starts):
    d=np.full(len(adj),10**6,dtype=np.int32);q=deque(starts)
    for i in starts:d[i]=0
    while q:
        u=q.popleft()
        for v in adj[u]:
            if d[v]>d[u]+1:d[v]=d[u]+1;q.append(v)
    return d

def build(c,edges,K):
    N=c.num_detectors;n=max(v for _,v,*_ in edges)+1
    full=[[] for _ in range(n)];b=[[],[]]
    er=[];ec=[];ev=[];starts=np.zeros(N,np.int64);ends=np.zeros(N,np.int64)
    for u,v,l,p,m in edges:
        full[u].append(v);full[v].append(u)
        need=Fraction(m,1000);assert p<=need
        if v>=N:
            b[l].append(v)
            if l==1:starts[u]+=m
            else:ends[u]+=m
        else:
            assert l==0
            er.extend((u,v));ec.extend((v,u));ev.extend((m,m))
    D0=multi_dist(full,b[0])[:N];D1=multi_dist(full,b[1])[:N];DA=np.minimum(D0,D1)
    E=csr_matrix((np.array(ev,dtype=np.int64),(er,ec)),shape=(N,N),dtype=np.int64)
    A=E.copy();A.data[:]=1
    # Compute exact integer shortest-path distance by bounded BFS per detector,
    # through interior vertices only. Build g-specific sparse relation matrices.
    rs=[[] for _ in range(K+1)];cs=[[] for _ in range(K+1)]
    for v in range(N):
        seen={v};front=[v]
        rs[0].append(v);cs[0].append(v)
        for g in range(1,K+1):
            nxt=[]
            for u in front:
                for s in full[u]:
                    if s<N and s not in seen:
                        seen.add(s);nxt.append(s)
            for s in nxt:
                if g<=DA[v]+DA[s]:rs[g].append(s);cs[g].append(v)
            front=nxt
            if not front:break
    G=[csr_matrix((np.ones(len(r),dtype=np.int64),(r,cs[g])),shape=(N,N),dtype=np.int64) for g,r in enumerate(rs)]
    return N,D0,D1,DA,E,starts,ends,G

def upper(c,d,edges,K):
    N,D0,D1,DA,E,starts,ends,G=build(c,edges,K)
    # prefix collapsed: only nearest compatible logical boundary can be chosen
    pre=np.zeros((K+1,N),dtype=np.int64)
    for j in range(K+1):pre[j,(D1==j)&(D1==DA)]=S
    mass=np.zeros_like(pre);done=np.zeros(K+1,dtype=np.int64)
    # first fault starts on L1 boundary; each boundary fault edge distinct.
    mass[0]=(starts*S+DEN-1)//DEN
    # or starts after correction-only prefix at internal detector.
    for j in range(K+1):
        mass[j]=checked_add(mass[j],(matvec(E,pre[j])+DEN-1)//DEN)
        done[j]=(sum(int(a)*int(b) for a,b in zip(ends,pre[j]) if a)+DEN-1)//DEN
    totals=[]
    for k in range(1,K+1):
        final=0
        for j in range(k+1):
            final+=int(done[j])
            mask=(D0<=k-j)&(D0==DA)
            final+=sum(map(int,mass[j,mask]))
        if k<(d+1)//2:assert final==0
        totals.append((k,Fraction(final,S)))
        if k==K:break
        # Apply shortest-distance connector matrix then next fault edge.
        pre=np.zeros_like(pre)
        for j in range(K+1):
            for g in range(K+1-j):
                pre[j+g]=checked_add(pre[j+g],matvec(G[g],mass[j]))
        mass=np.zeros_like(pre);done=np.zeros_like(done)
        for j in range(K+1):
            mass[j]=(matvec(E,pre[j])+DEN-1)//DEN
            # Checked independently because np.dot can overflow despite small edge multiplicity.
            done[j]=(sum(int(a)*int(b) for a,b in zip(ends,pre[j]) if a)+DEN-1)//DEN
    return totals,{"detectors":N,"connector_nnz":[int(m.nnz) for m in G],"max_cost":K,"state_scale":S,"edge_upper_denominator":DEN}
if __name__=="__main__":
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--distance",type=int,required=True);p.add_argument("--K",type=int,required=True);x=p.parse_args()
    rows=[]
    for b in "xz":
        c=make_circuit(b,x.distance);_,es,_=graph_from_dem(c)
        ts,meta=upper(c,x.distance,es,x.K);r={"basis":b,"distance":x.distance,"terms":[[k,upper_decimal(v)] for k,v in ts],**meta}
        rows.append(r);print(r,flush=True)
    x.out.write_text(json.dumps(rows,indent=2)+"\n")
