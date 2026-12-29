"""Frame-aware clean packing obstruction and exact minimum-touch cut witness.

This is a fixed-ledger relaxation, not a realizable lifetime deletion proof.
At cap59 every critical source coordinate needs at least one changed interval.
The weighted shortest-path cover finds the lexicographic minimum (interval count, source touches) and (source touches, interval count) witnesses. Writes are reported, not optimized.
"""
import argparse
from bisect import bisect_left,bisect_right
from collections import Counter
import json
from pathlib import Path
from omega_r9_prune_clean import sha
from axiom_loop.ir.pressure import minimum_disturbance,verify_pressure

def load(life,idle,touch):
    L=[(int(q),int(a),int(b),kind) for q,a,b,kind in map(str.split,life.read_text().splitlines())]
    F=[tuple(map(int,x.split())) for x in idle.read_text().splitlines()]
    T=[]
    for row in map(str.split,touch.read_text().splitlines()):
        id,q,a,b,*rest=row
        if int(id)!=len(T) or (int(q),int(a),int(b),rest[0])!=L[len(T)]:raise ValueError("touch ledger mismatch")
        T.append(tuple(map(int,rest[1:])))
    if len(T)!=len(L):raise ValueError("touch count ledger")
    return L,F,T

def critical(L,F,cap):
    c=Counter();d=Counter()
    for q,a,b,t in L:c[a]+=1;c[b]-=1
    for q,a,b in F:d[a]+=1;d[b]-=1
    keys=sorted(c.keys()|d.keys());n=m=0;z=[]
    for a,b in zip(keys,keys[1:]):
        n+=c[a];m+=d[a]
        if n-m>cap:
            if z and z[-1][1]==a:z[-1][1]=b
            else:z.append([a,b])
    return z

def min_touch_cover(L,F,T,cap=59):
    if critical(L,F,cap+1):raise ValueError("coverage requires one-unit deficit only")
    z=critical(L,F,cap)
    if not z:return {"critical_segments":[],"cost":[0,0,0],"selected":[]}
    starts=[a for a,b in z];stops=[b for a,b in z]
    interval_proj=[]
    # Intervals may start/end inside a critical region. Split at all
    # source endpoints before constructing exact discrete coverage.
    endpoints=sorted({x for _,a,b,_ in L for x in (a,b)}|{x for a,b in z for x in (a,b)})
    refined=[];j=0
    for a,b in zip(endpoints,endpoints[1:]):
        while j<len(z) and z[j][1]<=a:j+=1
        if j<len(z) and z[j][0]<=a<b<=z[j][1]:refined.append((a,b))
    starts=[a for a,b in refined];stops=[b for a,b in refined]
    for i,(_,a,b,_) in enumerate(L):
        lo=bisect_left(starts,a);hi=bisect_right(stops,b)
        if lo<hi:interval_proj.append((lo,hi,i))
    bystart=sorted(interval_proj);available=[];j=0;N=len(refined)
    # Store every edge explicitly for independently checkable shortest-path
    # reduced-cost inequalities. Each edge covers the first uncovered segment.
    edges=[[] for _ in range(N)]
    for k in range(N):
        while j<len(bystart) and bystart[j][0]<=k:available.append(bystart[j]);j+=1
        available=[v for v in available if v[1]>k]
        edges[k]=[(hi,i) for lo,hi,i in available]
    def solve(touch_first):
        # Integer radix exceeds total possible secondary score.
        radix=(len(L)+1) if touch_first else (1+sum(x[0] for x in T))
        weight=lambda i: (T[i][0]*radix+1) if touch_first else (radix+T[i][0])
        best=[None]*(N+1);pred=[None]*(N+1);best[0]=0
        for k in range(N):
            if best[k] is None:continue
            for hi,i in edges[k]:
                v=best[k]+weight(i)
                if best[hi] is None or v<best[hi]:best[hi]=v;pred[hi]=(k,i)
        if best[N] is None:raise ValueError("uncovered critical coordinates")
        chosen=[];k=N
        while k:
            k,i=pred[k];chosen.append(i)
        chosen.reverse()
        # Verify the shortest-path dual independently from the recurrence:
        # every reachable edge obeys d[v]-d[u] <= edge weight and the selected
        # primal path has cost d[N], hence no lower-cost cover exists.
        tested=0
        for lo,hi,i in interval_proj:
            for k in range(lo,hi):
                if best[k] is not None:
                    if best[hi] is None or best[hi]-best[k]>weight(i):raise ValueError("dual violation")
                    tested+=1
        if sum(weight(i) for i in chosen)!=best[N]:raise ValueError("primal / dual mismatch")
        for a,c in refined:
            if not any(L[i][1]<=a<c<=L[i][2] for i in chosen):raise ValueError("selected interval gap")
        cost=[len(chosen),sum(T[i][0] for i in chosen),sum(T[i][1] for i in chosen)]
        return {"cost":cost,"certificate":{"radix":radix,"integer_optimum":best[N],"potentials":best,"verified_edges":tested},
                "selected":[{"id":i,"wire":L[i][0],"start":L[i][1],"end":L[i][2],"closure":L[i][3],"touches":T[i][0],"writes":T[i][1],"max_untouched_gap":T[i][4],"gap":[T[i][5],T[i][6]],"first_opcode":T[i][7],"last_opcode":T[i][8]} for i in chosen]}
    minimum_count=solve(False);minimum_touch=solve(True)
    w,report=minimum_disturbance([(a,b) for _,a,b,_ in L],[(a,b) for _,a,b in F],cap)
    if verify_pressure([(a,b) for _,a,b,_ in L],[(a,b) for _,a,b in F],cap,w)!=report or minimum_count["cost"][0]!=report["minimum_disturbed"]:raise ValueError("minimum cardinality discrepancy")
    return {"critical_segments":z,"critical_coordinates":sum(c-a for a,c in z),"refined_cover_segments":len(refined),"minimum_count_then_touch":minimum_count,"minimum_touch_then_count":minimum_touch}

def study(life,idle,touch,pressure,predicates,hmr,ssa):
    L,F,T=load(life,idle,touch);P=json.loads(pressure.read_text())
    stable={tuple(map(int,x[:3])) for x in map(str.split,predicates.read_text().splitlines())}
    def row(i):
        q,a,b,t=L[i];v=T[i]
        return {"id":i,"wire":q,"start":a,"end":b,"closure":t,"touches":v[0],"writes":v[1],"guarded":v[3],"maximum_gap":v[4],"gap":[v[5],v[6]],"stable_predicate":(q,a,b) in stable}
    result={"scope":"fixed exact ledger; zero-certified packing only, not a width or information theoretic lower bound","ledger_sha256":sha(life),"idle_sha256":sha(idle),"touch_sha256":sha(touch),"pressure_sha256":sha(pressure),"stable_predicate_proposals":len(stable),"witnesses":[]}
    for r in P["rows"]:
        if r["scratch_cap"]==60:continue
        ws=[row(i) for i in r["witness"]["disturbed"]]
        points=[]
        for p in r["witness"]["points"]:
            points.append({"point":p,"scratch_live":sum(a<=p<b for _,a,b,_ in L),"registered_clean_idle":sum(a<=p<b for _,a,b in F),"stable_predicates_live":sum(a<=p<b for _,a,b in stable)})
        result["witnesses"].append({"mode":r["mode"],"scratch_cap":r["scratch_cap"],"points":points,"lifetimes":ws,"touch_sum":sum(x["touches"] for x in ws)})
    result["minimum_touch_cap59"]=min_touch_cover(L,F,T)
    # Optimistically shorten HMR lifetimes regardless of classical alias
    # feasibility; measure whether even this coordinate relaxation hits cap59.
    for name,file in (("normal_hmr_advance",hmr),("ssa_relaxed_hmr_advance",ssa)):
        d={int(h):int(z)+1 for h,z,q,b in map(str.split,file.read_text().splitlines())}
        new=[(q,a,d[b-1] if t=="HMR" and b-1 in d and a<d[b-1]<b else b,t) for q,a,b,t in L]
        p=critical(new,F,59)
        result[name]={"proposals":len(d),"remaining_critical_segments":len(p),"remaining_critical_coordinates":sum(b-a for a,b in p)}
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("life","idle","touch","pressure","predicates","hmr","ssa","out"):p.add_argument(n,type=Path)
    a=p.parse_args();d=study(a.life,a.idle,a.touch,a.pressure,a.predicates,a.hmr,a.ssa);a.out.write_text(json.dumps(d,indent=2)+"\n")
    print(json.dumps({k:v["cost"] for k,v in d["minimum_touch_cap59"].items() if k.startswith("minimum_")},indent=2))
