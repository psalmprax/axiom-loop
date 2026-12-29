"""Union independent exact known-zero and untouched interval certificates."""
import argparse,json
from collections import defaultdict,Counter
from pathlib import Path
from omega_r9_prune_clean import sha
N=168219242
LEDGER="05887be48990ab884714fc14b9973ca9d3db8afaaa086058fd3295d5bd0a8090"
IDLE="87945c698889045c796b5cd762c1483d27feb982b11b284ea3a2e7c2603cbd76"

def combine(life,idle,affine,width=900,fixed=840,n=N):
    L=defaultdict(list);F=defaultdict(list)
    for q,a,b,t in life:
        if not fixed<=q<width or not 0<=a<b<=n:raise ValueError("scratch interval")
        L[q].append((a,b))
    for q,a,b in idle:
        if not 0<=q<fixed or not 0<=a<b<=n:raise ValueError("registered idle")
        F[q].append((a,b))
    for q in range(fixed,width):
        pos=0
        for a,b in sorted(L[q]):
            if a<pos:raise ValueError("overlapping scratch intervals")
            if pos<a:F[q].append((pos,a))
            pos=b
        if pos<n:F[q].append((pos,n))
    for q,a,b in affine:
        if not 0<=q<width or not 0<=a<b<=n:raise ValueError("affine idle interval")
        F[q].append((a,b))
    M={};changes=Counter()
    for q in range(width):
        r=[]
        for a,b in sorted(F[q]):
            if r and a<=r[-1][1]:r[-1][1]=max(b,r[-1][1])
            else:r.append([a,b])
        M[q]=r
        for a,b in r:changes[a]+=1;changes[b]-=1
    keys=sorted(set(changes)|{0,n});live=0;z=[];occ=Counter()
    for a,b in zip(keys,keys[1:]):
        live+=changes[a];occ[width-live]+=b-a
        if live==0:
            if z and z[-1][1]==a:z[-1][1]=b
            else:z.append([a,b])
    return M,z,occ

def main(life,idle,affine,out_idle,out_critical,out):
    if (sha(life),sha(idle))!=(LEDGER,IDLE):raise ValueError("frozen R39 ledger")
    L=[(int(q),int(a),int(b),t) for q,a,b,t in map(str.split,life.read_text().splitlines())]
    F=[tuple(map(int,x.split())) for x in idle.read_text().splitlines()]
    A=[tuple(map(int,x.split())) for x in affine.read_text().splitlines()]
    M,z,occ=combine(L,F,A)
    out_idle.write_text("".join(f"{q}\t{a}\t{b}\n" for q,r in M.items() for a,b in r))
    out_critical.write_text("".join(f"{a} {b}\n" for a,b in z))
    p=(112456256,120876535,146543119,153069036,156147608,167497393)
    r={"affine_idle_windows":len(A),"unified_idle_windows":sum(map(len,M.values())),"peak":max(occ),"peak900_coordinates":occ[900],"peak900_segments":len(z),"witness_idle_slots":{x:[q for q,rs in M.items() if any(a<=x<b for a,b in rs)] for x in p},"pointwise_allocator_feasible_899":max(occ)<=899,"scope":"zero-certified untouched intervals only, not information-theoretic impossibility"}
    out.write_text(json.dumps(r,indent=2)+"\n")
    return r
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("life","idle","affine","out_idle","out_critical","out"):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(main(a.life,a.idle,a.affine,a.out_idle,a.out_critical,a.out)))
