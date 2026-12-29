"""Conservative affine-invariant transport across actual low-touch target.

Rows are exact Boolean equations in present quantum wire coordinates with an
extra constant coordinate. Irreversible/unknown nonlinear target updates
project away dependent constraints; unconditional HMR adds a reset equation.
A missing row is a failure of this abstraction, not impossibility.
"""
import argparse,json
from pathlib import Path
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import sha
PIN="85580d99b0d71753e4a07f346e532c00eee9e886ff7943755fc2df0b12872af7"
LEDGER="05887be48990ab884714fc14b9973ca9d3db8afaaa086058fd3295d5bd0a8090"
IDLE="87945c698889045c796b5cd762c1483d27feb982b11b284ea3a2e7c2603cbd76"

class Affine:
    def __init__(self,width,zeros):
        self.width=width;self.rows=[1<<w for w in sorted(set(zeros))]
    def project(self,t):
        m=1<<t;z=next((x for x in self.rows if x&m),0)
        if z:self.rows=[x^z if x&m else x for x in self.rows if x!=z]
    def relation(self,t):
        return min((x for x in self.rows if x>>t&1),key=int.bit_count,default=0)
    def step(self,e,depth):
        o,qs,_,_=e;k=o&127;guard=bool(o&128 or depth)
        if k in (17,33) and not guard:
            t=qs[-1];delta=1<<(self.width if k==17 else qs[0]);self.rows=[r^delta if r>>t&1 else r for r in self.rows]
        elif k==34 and not guard:
            x,y=qs;m=(1<<x)|(1<<y);self.rows=[r^m if (r>>x^r>>y)&1 else r for r in self.rows]
        elif k==80:
            self.project(qs[0])
            if not guard:self.rows.append(1<<qs[0])
        elif k in (17,33,49,34,50):
            for t in (qs[-2:] if k in (34,50) else qs[-1:]):self.project(t)
        elif k not in (0,1,16,32,48,64,65,66):raise ValueError("unsupported operation")
    def report(self,t):
        r=self.relation(t)
        return {"constraint_rank":len(self.rows),"target_relation":[k for k in range(self.width+1) if r>>k&1]}

def run(source,ledger,idle):
    if (sha(source),sha(ledger),sha(idle))!=(PIN,LEDGER,IDLE):raise ValueError("unrecognized frozen framed inputs")
    a,b,q=153067906,153073476,868
    L=[(int(w),int(s),int(t),k) for w,s,t,k in map(str.split,ledger.read_text().splitlines())]
    F=[tuple(map(int,x.split())) for x in idle.read_text().splitlines()]
    zeros=(set(range(840,900))-{w for w,s,t,_ in L if s<a<t})|{w for w,s,t in F if s<=a<t}
    events,depths=window(source,a,b)
    model=Affine(900,zeros);probes={a,153067948,153067991,153069036,153073193};r=[];lost=None
    for i,(op,depth) in enumerate(zip(events,depths,strict=True),a):
        if i in probes:r.append({"source_position":i,**model.report(q)})
        pre=bool(model.relation(q));model.step(op,depth)
        if pre and not model.relation(q) and lost is None:lost={"at":i,"operation":op}
    return {"source_sha256":PIN,"witness_id":2556,"wire":q,"range":[a,b],"events":len(events),"certified_initial_zeros":sorted(zeros),"observations":r,"first_lost_target_constraint":lost,"admitted_width_change":False,"scope":"sound conservative affine projection; no row at a cut is not proof no nonlinear or affine representation exists"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("source","ledger","idle","out"):p.add_argument(n,type=Path)
    a=p.parse_args();a.out.write_text(json.dumps(run(a.source,a.ledger,a.idle),indent=2)+"\n")
