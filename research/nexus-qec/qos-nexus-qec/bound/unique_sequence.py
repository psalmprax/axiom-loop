"""Refined fault-sequence collapse with safe unique-geodesic tie discount."""
from collections import deque
from fractions import Fraction as Q
import numpy as np
from scipy.sparse import csr_matrix
from fault_sequence import S,DEN,MAX,checked_add,matvec
from graph_bound import make_circuit,graph_from_dem
from graph_tight import upper_decimal
TIE=Q(65,128)
def multi_dist(adj,starts):
    d=np.full(len(adj),10**6,dtype=np.int32);ways=np.zeros(len(adj),dtype=np.int8);q=deque(starts)
    for i in starts:d[i]=0;ways[i]=1
    while q:
        u=q.popleft()
        for v in adj[u]:
            if d[v]>d[u]+1:d[v]=d[u]+1;ways[v]=ways[u];q.append(v)
            elif d[v]==d[u]+1:ways[v]=min(2,int(ways[v])+int(ways[u]))
    return d,ways

def build(c,edges,K):
    N=c.num_detectors;n=max(v for _,v,*_ in edges)+1
    full=[[] for _ in range(n)];b=[[],[]]
    er=[];ec=[];ev=[];starts=np.zeros(N,np.int64);ends=np.zeros(N,np.int64)
    for u,v,l,p,m in edges:
        full[u].append(v);full[v].append(u);assert p<=Q(m,1000)
        if v>=N:
            b[l].append(v)
            if l==1:starts[u]+=m
            else:ends[u]+=m
        else:
            assert l==0;er.extend((u,v));ec.extend((v,u));ev.extend((m,m))
    D0,W0=multi_dist(full,b[0]);D1,W1=multi_dist(full,b[1]);D0=D0[:N];D1=D1[:N];W0=W0[:N];W1=W1[:N]
    DA=np.minimum(D0,D1)
    E=csr_matrix((np.array(ev,dtype=np.int64),(er,ec)),shape=(N,N),dtype=np.int64)
    rs=[[[] for _ in range(K+1)] for _ in range(2)];cs=[[[] for _ in range(K+1)] for _ in range(2)]
    for v in range(N):
        seen={v:0};ways={v:1};front=[v]
        rs[0][0].append(v);cs[0][0].append(v)
        for g in range(1,K+1):
            nxt=[]
            for u in front:
                for s in full[u]:
                    if s>=N:continue
                    if s not in seen:
                        seen[s]=g;ways[s]=ways[u];nxt.append(s)
                    elif seen[s]==g:ways[s]=min(2,ways[s]+ways[u])
            for s in nxt:
                if g<=DA[v]+DA[s]:
                    cat=int(ways[s]>1);rs[cat][g].append(s);cs[cat][g].append(v)
            front=nxt
            if not front:break
    G=[[csr_matrix((np.ones(len(r),dtype=np.int64),(r,cs[cat][g])),shape=(N,N),dtype=np.int64) for g,r in enumerate(rs[cat])] for cat in range(2)]
    return N,D0,D1,DA,W0,W1,E,starts,ends,G

def upper(c,d,edges,K):
    N,D0,D1,DA,W0,W1,E,starts,ends,G=build(c,edges,K)
    pre=np.zeros((2,K+1,N),dtype=np.int64)
    for j in range(K+1):
        m=(D1==j)&(D1==DA)
        pre[0,j,m&(W1==1)]=S;pre[1,j,m&(W1>1)]=S
    mass=np.zeros_like(pre);done=np.zeros((2,K+1),dtype=np.int64)
    assert int(starts.max(initial=0))*S+DEN<=MAX
    mass[0,0]=(starts*S+DEN-1)//DEN
    def advance(pre,mass,done):
        for cat in range(2):
            for j in range(K+1):
                y=matvec(E,pre[cat,j]);assert int(y.max(initial=0))+DEN<=MAX
                mass[cat,j]=checked_add(mass[cat,j],(y+DEN-1)//DEN)
                value=(sum(int(a)*int(b) for a,b in zip(ends,pre[cat,j]) if a)+DEN-1)//DEN
                assert value<=MAX;done[cat,j]=value
    advance(pre,mass,done)
    totals=[];meta_terms=[]
    for k in range(1,K+1):
        # If all correction connectors are unique AND c=k, one possible
        # correction set is determined by the oriented fault sequence. For
        # genuine distinct-edge witness, tie probability <=65/128. Nonunique
        # connector cases and strict majority remain full probability.
        full=0;tie=0
        for j in range(k+1):
            for cat in range(2):
                v=int(done[cat,j])
                if cat==0 and j==k:tie+=v
                else:full+=v
            mask=(D0<=k-j)&(D0==DA)
            unique_tie=mask&(D0==k-j)&(W0==1)
            tie+=sum(map(int,mass[0,j,unique_tie]))
            full+=sum(map(int,mass[0,j,mask&~unique_tie]))
            full+=sum(map(int,mass[1,j,mask]))
        if k<(d+1)//2:assert full==tie==0
        totals.append((k,Q(full,S)+TIE*Q(tie,S)))
        meta_terms.append([k,full,tie])
        if k==K:break
        pre=np.zeros_like(pre)
        for j in range(K+1):
            for g in range(K+1-j):
                # unique→unique or unique→nonunique; nonunique persists.
                pre[0,j+g]=checked_add(pre[0,j+g],matvec(G[0][g],mass[0,j]))
                for cat in range(2):
                    pre[1,j+g]=checked_add(pre[1,j+g],matvec(G[cat][g],mass[1,j]))
                pre[1,j+g]=checked_add(pre[1,j+g],matvec(G[1][g],mass[0,j]))
        mass=np.zeros_like(pre);done=np.zeros_like(done);advance(pre,mass,done)
    return totals,{"detectors":N,"connector_nnz_unique":[int(m.nnz) for m in G[0]],"connector_nnz_nonunique":[int(m.nnz) for m in G[1]],
                   "max_cost":K,"state_scale":S,"edge_upper_denominator":DEN,"unique_tie_probability_upper":"65/128","scaled_full_and_unique_tie_mass":meta_terms}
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
