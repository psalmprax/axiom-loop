"""Finite equal-process-time allocation duel incl. all pilot work."""
import time,random,json,argparse
from pathlib import Path
from axiom_gtc.hardware_joint_search import SIZES,size,screen
from geometry_search import rank_for

def arm(mode,seed,seconds):
    if mode not in ("fixed","adaptive") or seconds<=0:raise ValueError("budget")
    rng=random.Random(seed);starts=[rng.randrange(size(n))for n in SIZES]
    pos=[0]*4;hits=[0]*4;sparse=[0]*4;best=[None]*4
    begin=time.process_time_ns();end=begin+int(seconds*1e9)
    def step(i):
        n=SIZES[i]
        if pos[i]>=size(n):return False
        j=(starts[i]+pos[i])%size(n);pos[i]+=1
        r=screen(n,rank_for(n,j))
        if r:
            hits[i]+=1
            if r["degree"]<=5 and r["edges"]<=4*n:sparse[i]+=1
            k=(r["edges"],r["degree"])
            if best[i]is None or k<tuple(best[i]):best[i]=list(k)
        return True
    pilot=128
    for _ in range(pilot):
        for i in range(4):step(i)
    weights=[x+1 for x in sparse];weights=[1]*4 if mode=="fixed" else weights
    i=0
    while time.process_time_ns()<end and any(pos[j]<size(n)for j,n in enumerate(SIZES)):
        if mode=="fixed":j=i%4;i+=1
        else:
            # 25% uniform exploration; remaining allocations based on pilot.
            j=rng.randrange(4)if rng.random()<.25 else rng.choices(range(4),weights)[0]
        step(j)
    elapsed=time.process_time_ns()-begin
    return dict(mode=mode,seed=seed,requested_cpu_ns=int(seconds*1e9),actual_cpu_ns=elapsed,
                evaluated=sum(pos),valid=sum(hits),sparse=sum(sparse),allocations=dict(zip(SIZES,pos)),frontier=best,pilot_included=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--seconds",type=float,default=1.0);a=p.parse_args()
    rows=[]
    for seed in range(311251,311257):
        for mode in ("fixed","adaptive"):
            r=arm(mode,seed,a.seconds);rows.append(r);print(r,flush=True)
    a.out.write_text(json.dumps(dict(scope="equal requested process-CPU budget inclusive of pilot, scheduling, rejection and search; observed timing not deterministic; bounded allocation improvement, not general RSI",rows=rows),indent=2)+"\n")
