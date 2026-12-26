"""Final-circuit fixed-lifetime and optimistic registered-gap lower bounds.

This is a screening certificate, not an emitted narrower circuit.
"""
import argparse,json
from collections import defaultdict
from pathlib import Path
from axiom_gtc.omega_interval_allocation import allocate
from apedp_dyn.omega_interval_certificate import verify_allocation
from omega_global_borrow import plan,verify,coverage

def optimistic_bound(scratch,gaps,capacity=49):
    events=defaultdict(lambda:[0,0])
    for rows,k in ((scratch,0),(gaps,1)):
        for _,a,b,*_ in rows:
            if not 0<=a<b: raise ValueError('invalid half-open interval')
            events[a][k]+=1;events[b][k]-=1
    live=idle=0;peak=steps=0;witness=None;previous=None
    for t,(dl,di) in sorted(events.items()):
        if previous is not None and t>previous:
            n=max(0,live-idle)
            if n>peak:peak=n;witness=previous
            if n>capacity:steps+=t-previous
        live+=dl;idle+=di;previous=t
        if min(live,idle)<0:raise ValueError('negative occupancy')
    if live or idle:raise ValueError('unbalanced intervals')
    return {'optimistic_peak':peak,'optimistic_witness_gate':witness,'optimistic_over_capacity_steps':steps,'capacity':capacity}

def study(scratch,gaps):
    original=verify_allocation(scratch,allocate(scratch))
    borrowed,remaining=plan(scratch,gaps)
    count=verify(scratch,gaps,borrowed,remaining)
    reduced=verify_allocation(remaining,allocate(remaining))
    optimistic=optimistic_bound(scratch,gaps)
    return {'status':'FIXED_LIFETIME_SCREEN_ONLY','original':original,'remaining':reduced,'greedy_borrowed':count,'registered_gaps':len(gaps),'coverage':coverage(scratch,gaps,borrowed),'optimistic':optimistic,'width_target':889,'fixed_registers':840,'narrower_circuit_emitted':False}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('lifetimes','idle','out'):p.add_argument(name,type=Path)
    a=p.parse_args()
    scratch=[(int(q),int(l),int(r),k) for q,l,r,k in map(str.split,a.lifetimes.read_text().splitlines())]
    gaps=[tuple(map(int,l.split())) for l in a.idle.read_text().splitlines()]
    result=study(scratch,gaps);a.out.write_text(json.dumps(result,indent=2)+'\n')
