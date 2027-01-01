"""Exact four-logical-lane multi-output architecture synthesis and noisy execution."""
from collections import deque
from itertools import combinations
from functools import lru_cache
import argparse,heapq,json,sys
from pathlib import Path
import numpy as np
import stim
from code_design import trial
from topology import bridge
from async_trial import ROOT
from hardware import physical
from campaign import ideal_grid
sys.path.insert(0,str(ROOT/"r7"))
from logical import patch

N=4
IDENTITY=tuple(1<<j for j in range(N))
GOAL=(1,2,5,9)
EDGES=tuple((a,b)for a in range(N)for b in range(N)if abs(a-b)==1)
LAYERS=[(e,)for e in EDGES]+[x for x in combinations(EDGES,2)if len(set(sum(x,())))==4]

def action(layers):
    rows=list(IDENTITY)
    for layer in layers:
        if len(set(sum(tuple(layer),())))!=2*len(layer) or any(tuple(e)not in EDGES for e in layer):raise ValueError("invalid layer")
        for a,b in layer:rows[b]^=rows[a]
    return tuple(rows)

def optimize(target=GOAL):
    # Dijkstra over GL(4,2) with lexicographic (extraction cycles, CX count).
    q=[(0,0,IDENTITY)];best={IDENTITY:(0,0)};parent={}
    while q:
        d,g,s=heapq.heappop(q)
        if best[s]!=(d,g):continue
        if s==target:break
        for layer in LAYERS:
            t=list(s)
            for a,b in layer:t[b]^=t[a]
            t=tuple(t);k=d+1,g+len(layer)
            if t not in best or k<best[t]:best[t]=k;parent[t]=(s,layer);heapq.heappush(q,(*k,t))
    else:raise ValueError("unreachable")
    out=[];s=target
    while s!=IDENTITY:s,l=parent[s];out.append(l)
    out.reverse()
    if action(out)!=target:raise ValueError("synthesis mismatch")
    return out,dict(explored_states=len(best),cycles=best[target][0],gates=best[target][1])

def minimum_count(target=GOAL):
    q=deque([IDENTITY]);seen={IDENTITY:0}
    while q:
        s=q.popleft()
        if s==target:return seen[s]
        for a,b in EDGES:
            t=list(s);t[b]^=t[a];t=tuple(t)
            if t not in seen:seen[t]=seen[s]+1;q.append(t)
    raise ValueError("unreachable")

def prior():
    return [[e]for j in (2,3)for e in bridge(list(range(j+1)))]

def circuit(layers,basis,bits=0,distance=3):
    if action(layers)!=GOAL:raise ValueError("logical target")
    coords,data,anc,xs,checks,logical=patch(distance);stride=max(coords)+1;c=stim.Circuit()
    def ids(j,qs):return [q+j*stride for q in qs]
    def det(indices):c.append("DETECTOR",[stim.target_rec(k-c.num_measurements)for k in indices])
    for j in range(N):
        for q,(x,y)in coords.items():c.append("QUBIT_COORDS",ids(j,[q]),[x+j*(2*distance+2),y])
        c.append("RX"if basis=="x"else "R",ids(j,data))
        for q in anc:c.append("RX"if q in xs else "R",ids(j,[q]))
    c.append("TICK")
    if bits:
        for j in range(N):
            if bits>>j&1:c.append("Z"if basis=="x"else "X",ids(j,logical["z"if basis=="x"else "x"]))
        c.append("TICK")
    last={}
    for layer in [()]*distance+list(layers)+[()]*(distance-1):
        if layer:
            c.append("CX",[q+j*stride for a,b in layer for q in data for j in (a,b)]);c.append("TICK")
        for l in checks:
            c.append("CX",[v for j in range(N)for v in ids(j,l)]);c.append("TICK")
        new={}
        for j in range(N):
            for q in anc:
                new[j,q]=c.num_measurements;c.append("MRX"if q in xs else "MR",ids(j,[q]))
        for j in range(N):
            for q in anc:
                if not last:
                    if (q in xs)==(basis=="x"):det([new[j,q]])
                else:
                    prev=[last[j,q]]
                    for a,b in layer:
                        dest,src=(a,b)if q in xs else (b,a)
                        if j==dest:prev.append(last[src,q])
                    det([new[j,q],*prev])
        last=new;c.append("TICK")
    for j in range(N):
        k=c.num_measurements;c.append("MX"if basis=="x"else "M",ids(j,data));final=dict(zip(data,range(k,c.num_measurements)))
        for q in anc:
            if (q in xs)==(basis=="x"):
                x,y=coords[q];det([last[j,q],*(final[v]for v in data if abs(coords[v][0]-x)==abs(coords[v][1]-y)==1)])
        c.append("OBSERVABLE_INCLUDE",[stim.target_rec(final[q]-c.num_measurements)for q in logical[basis]],[j])
    c.detector_error_model()
    return c

def truth(layers):
    checked=0
    for b in "xz":
        for bits in range(1<<N):
            c=circuit(layers,b,bits);a=c.compile_sampler(seed=311+bits).sample(8);obs=[];offset=0
            for i in c:
                offset+=i.num_measurements
                if i.name=="OBSERVABLE_INCLUDE":obs.append(a[:,[offset+t.value for t in i.targets_copy()]].sum(axis=1)%2)
            v=bits
            for layer in layers:
                for x,y in layer:
                    if b=="x":x,y=y,x
                    if v>>x&1:v^=1<<y
            if not np.all(np.asarray(obs).T @ [1,2,4,8]==v):raise ValueError("truth table")
            checked+=len(a)
    return checked

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--shots",type=int,default=1024);a=p.parse_args()
    base=prior();win,cert=optimize();cert["minimum_cx_count"]=minimum_count();rows=[]
    for name,l in (("prior_bridge",base),("joint",win)):
        checked=truth(l)
        for b in "xz":
            src=circuit(l,b);c,res=physical(src,ideal_grid());r=dict(name=name,basis=b,cx_count=sum(map(len,l)),cycles=len(l),truth_shots=checked,
                resources=res,rows=trial(c,a.shots,311721+(b=="z")))
            rows.append(r);print(r,flush=True)
    a.out.write_text(json.dumps(dict(scope="exact nearest-neighbor four-lane Clifford linear map, separately modeled repeated extraction and synthetic correlated stress; not universal or hardware validated",goal=GOAL,baseline=base,optimal=win,certificate=cert,rows=rows),indent=2)+"\n")
