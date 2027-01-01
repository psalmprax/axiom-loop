"""Three-limb outward integer walk count for unchanged repeated surface-memory model."""
import argparse,hashlib,json
from pathlib import Path
from fractions import Fraction as F
import numpy as np
from graph_bound import make_circuit,graph_from_dem
from graph_tight import ceilfrac

B=10**12; L=3; SCALE=B**L; D=10000; M=64
SOURCE_PINS={"graph_bound.py":"5d2f6fc1cbe42988a37cb4d89a01b311027f69563f84ec3318e99d5675bef8c6","graph_tight.py":"7e16d92860dc59cae2f5e82e25cf7da8891c13bf484ef96151aeb67bf8eb6079"}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def upper_decimal(q):
    u=10**45;k=(q.numerator*u+q.denominator-1)//q.denominator
    return f"{k//u}.{k%u:045d}"
def sum_exact(a):
    return sum(B**i*sum(map(int,a[...,i].flat)) for i in range(L))
def normalize(x):
    for i in range(L-1):
        x[...,i+1]+=x[...,i]//B;x[...,i]%=B
    return x
def scatter(x,dst,src,rev,last):
    y=np.zeros((len(x),last,L),np.int64)
    for k in range(len(x)):
        for i in range(L):np.add.at(y[k,:,i],dst,x[k,:,i])
    v=y[:,src]-x[:,rev]
    normalize(v)
    assert (v[...,-1]>=0).all() and int(v[...,-1].max(initial=0))<=6*B
    return v
def multiply(v,weight):
    assert int(weight.max(initial=0))*12*B<2**63
    return v*weight[None,:,None]
def div_round(z):
    normalize(z)
    assert (z>=0).all()
    q=np.zeros_like(z);rem=np.zeros(z.shape[:-1],dtype=np.int64)
    for i in range(L-1,-1,-1):
        num=rem*B+z[...,i]
        q[...,i]=num//D;rem=num%D
    q[...,0]+=(rem!=0)
    normalize(q)
    assert int(q[...,-1].max(initial=0))<B
    return q
def init(w,mask):
    assert SCALE%D==0 and (SCALE//D)%(B**(L-1))==0
    out=np.zeros((len(w),L),np.int64)
    out[...,-1]=np.where(mask,w*(SCALE//D//(B**(L-1))),0)
    return out

def bound(c,d,edges,t=30,K=55):
    N=c.num_detectors;last=max(v for _,v,*_ in edges)+1
    ends=np.array([(u,v) for u,v,*_ in edges],np.int64)
    src=ends.reshape(-1);dst=ends[:,::-1].reshape(-1);rev=np.arange(len(src))^1
    p0=np.repeat(np.array([ceilfrac((1-p)/t,D) for _,_,_,p,_ in edges],np.int64),2)
    p1=np.repeat(np.array([ceilfrac(p*t,D) for _,_,_,p,_ in edges],np.int64),2);w=p0+p1
    s0=np.repeat(np.array([v>=N and l==1 for u,v,l,p,k in edges]),2)&(src>=N)
    s1=np.repeat(np.array([v>=N and l==0 for u,v,l,p,k in edges]),2)&(dst>=N)
    x=np.stack((init(p0,s0),init(p1,s0)));ag=init(w,s0)[None,:,:]
    degree=np.bincount(src,minlength=last);assert int(degree.max())<=6
    from collections import deque
    graph=[[] for _ in range(last)];l0=[];l1=[]
    for u,v,lab,*_ in edges:
        graph[u].append(v);graph[v].append(u)
        if v>=N:(l1 if lab else l0).append(v)
    dist={v:0 for v in l1};todo=deque(l1)
    while todo:
        u=todo.popleft()
        for v in graph[u]:
            if v not in dist:dist[v]=dist[u]+1;todo.append(v)
    assert min(dist[v] for v in l0 if v in dist)==d
    sums=np.zeros(last,np.int64);np.add.at(sums,src,w);r=F(int(np.max(sums[src]-w)),D);assert r<1
    terms=[]
    for l in range(1,K+1):
        mass=[sum_exact(z[s1]) for z in x]
        if l<d:assert not any(mass)
        else:
            term=sum((F(M+1,2*M) if 2*k==l else 1)*F(mass[k],SCALE*t**(2*k-l)) for k in range((l+1)//2,l+1))
            terms.append((l,term))
        if l==K:break
        v=scatter(x,dst,src,rev,last)
        z=np.zeros((len(x)+1,len(src),L),np.int64)
        z[:-1]+=multiply(v,p0);z[1:]+=multiply(v,p1)
        x=div_round(z)
        v=scatter(ag,dst,src,rev,last);ag=div_round(multiply(v,w))
    finite=sum(x[1] for x in terms)
    terminal_mass=F(sum_exact(ag),SCALE);tail=terminal_mass*r/(1-r);total=finite+tail
    return {"distance":d,"shortest_logical_path":d,"qubits_per_logical":2*d*d-1,"t":t,"K":K,"state_scale":SCALE,"weight_scale":D,"r":str(r),
            "finite_upper":str(finite),"tail_upper":str(tail),"upper":str(total),"upper_decimal":upper_decimal(total),
            "joint_both_10m_if_symmetric":upper_decimal(total*20_000_000),"terms":[[l,str(v)] for l,v in terms]},total
if __name__=="__main__":
    import graph_bound,graph_tight
    for m in (graph_bound,graph_tight):assert sha(m.__file__)==SOURCE_PINS[Path(m.__file__).name]
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--distances",nargs="+",type=int,default=[25,27,29]);p.add_argument("--K",type=int,default=55);p.add_argument("--tilt",type=int,default=30);x=p.parse_args()
    rows=[]
    for d in x.distances:
        vals=[]
        for b in "xz":
            c=make_circuit(b,d);_,es,_=graph_from_dem(c);row,v=bound(c,d,es,x.tilt,x.K);row["basis"]=b;vals.append(v);rows.append(row);print(d,b,row["upper_decimal"],flush=True)
        q=10_000_000*sum(vals);rows[-1]["joint_10m"]=str(q);rows[-1]["joint_10m_upper"]=upper_decimal(q);rows[-1]["target_met"]=q<=F(1,10**13);print(d,rows[-1]["joint_10m_upper"],flush=True)
    x.out.write_text(json.dumps({"scope":"same independent phenomenological graphlike surface memory; integer outward proof, averaged tie weights; ideal gates/reset","source_pins":SOURCE_PINS,"rows":rows},indent=2)+"\n")
