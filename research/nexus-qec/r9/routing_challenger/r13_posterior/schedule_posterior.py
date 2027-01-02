"""Common alpha schedule policy chosen by equal-weight exact model Bayes
risk over X/Z, applied equally to both architectures; no sampled labels.
R13 overlap model recomputes overlap fractions from actual timestamps.
Frozen fresh admission seed 19386721, 131072 shots per arm/basis/profile.
"""
from pathlib import Path
import sys,json,time,gc,hashlib
import numpy as np
from qiskit import qpy
import stim
from faults import signatures,masks
from axiom_gtc.hardware_posterior import posterior
from physical_search import model as orig_model,network,profile,overlaps
import snapshot as snap
out=Path(sys.argv[1]);prior=Path(sys.argv[2]);candidate=Path(sys.argv[3])
# Exact same independently verified idle-time conversion from prior package.
srcdefs=(candidate/'idle_schedule.py').read_text().split('res={}')[0]
srcdefs=srcdefs.replace('out=Path(sys.argv[1]);prior=Path(sys.argv[2])','out=Path(sys.argv[1]);prior=Path(sys.argv[2])')
exec(srcdefs,globals())
# Reuse full posterior exact marginal and inference functions with fresh seed.
pdefs=Path(__file__).with_name('full_posterior.py').read_text().split('results={}')[0]
pdefs=pdefs.replace('holdout=18623719','holdout=19386721')
exec(pdefs,globals())
# Preserve model meaning under non-ASAP schedule: derive overlap from actual
# timestamped ECR events, not original ASAP times; all else same R13.
def scheduled_overlap(qc,starts):
    events=[]
    for k,(name,ids,dur) in enumerate(info(qc)):
        if name=='ecr':events.append((float(starts[k]),float(starts[k]+dur),tuple(ids)))
    _,pairs,_,_,_=network();adj=set(pairs);fractions=[]
    for i,(a,b,qs) in enumerate(events):
        intervals=[]
        for j,(u,v,rs) in enumerate(events):
            if i==j or set(qs)&set(rs) or not any(tuple(sorted((q,r))) in adj for q in qs for r in rs):continue
            lo,hi=max(a,u),min(b,v)
            if lo<hi:intervals.append((lo,hi))
        merged=[]
        for lo,hi in sorted(intervals):
            if merged and lo<=merged[-1][1]:merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
            else:merged.append((lo,hi))
        fractions.append(sum(v-u for u,v in merged)/(b-a))
    return fractions
def explicit_model(c,qc,label,starts):
    if label!='overlap':return orig_model(c,qc,label)
    fractions=scheduled_overlap(qc,starts);out=stim.Circuit();i=0
    for op in profile(c,'drift'):
        out.append(op)
        if op.name=='CX':
            ids=[t.value for t in op.targets_copy()]
            for a,b in zip(ids[::2],ids[1::2]):
                p=.005*fractions[i];i+=1
                if p:out.append('E',[stim.target_z(a),stim.target_z(b)],p)
    assert i==len(fractions)
    return out
arms={'incumbent144':{b:prior/f'rot-13-0-0-{b}-exact3.qpy' for b in 'xz'},'candidate141':{b:candidate/f'resource141-{b}.qpy' for b in 'xz'}}
alpha_values=(0.,.5,1.)
static={};selected={};cache={}
for arm,paths in arms.items():
    by_alpha={}
    for b,p in paths.items():
        src=stim.Circuit((snap.HERE.parent/'r13/binaries'/f'rot-13-0-0-{b}.stim').read_text())
        with p.open('rb') as f:qc,=qpy.load(f)
        a0,span=schedule(qc,'asap');a1,span1=schedule(qc,'calibrated')
        assert abs(span-span1)<1e-6
        assert np.allclose(scheduled_overlap(qc,a0),overlaps(qc),atol=1e-10)
        for alpha in alpha_values:
            starts=(1-alpha)*a0+alpha*a1
            c,r=scheduled_convert(qc,src,starts,span)
            ll,counter,n,o=signatures(c)
            mat,dec,dist=posterior(ll,n,o)
            margin=direct_marginal(ll,n,o,mat)
            del mat;gc.collect()
            row=dict(alpha=alpha,basis=b,bayes=dist,direct_margin=margin,resources=r,overlap_sum=sum(scheduled_overlap(qc,starts)),decision_sha256=hashlib.sha256(dec.tobytes()).hexdigest(),starts_ns=starts.tolist())
            by_alpha.setdefault(str(alpha),{})[b]=row
            cache[(arm,b,alpha)]=(c,qc,src,dec,starts)
            print('static',arm,b,alpha,dist['modeled_bayes_failure'],r['idle_ns'],flush=True)
    choice=min(alpha_values,key=lambda a:(sum(by_alpha[str(a)][b]['bayes']['modeled_bayes_failure'] for b in 'xz'),a))
    selected[arm]=choice;static[arm]=by_alpha
    print('selected',arm,choice,flush=True)
    for k in list(cache):
        if k[0]==arm and k[2]!=choice:del cache[k]
    (out/'schedule-static.json').write_text(json.dumps(dict(static=static,selected=selected),indent=2)+'\n')
# Now the policy is frozen. No holdout result affects it.
results={}
for arm,alpha in selected.items():
    for b in 'xz':
        c,qc,src,dec,starts=cache[(arm,b,alpha)]
        # Reuse exact profile sampler; overlap is adjusted to explicit schedule.
        model=lambda c0,q0,label:explicit_model(c0,q0,label,starts)
        rows=sample(c,qc,src,dec,b,arm)
        results[arm+'-'+b]=dict(alpha=alpha,basis=b,resources=static[arm][str(alpha)][b]['resources'],profiles=rows)
        (out/'schedule-holdout.json').write_text(json.dumps(results,indent=2)+'\n')
stats=[]
for b in 'xz':
    a=results['incumbent144-'+b];c=results['candidate141-'+b]
    for label in profiles:
        old=a['profiles'][label];new=c['profiles'][label]
        stats.append(dict(basis=b,profile=label,incumbent=old['posterior_failures'],candidate=new['posterior_failures'],separated=new['posterior_interval']['upper']<old['posterior_interval']['lower']))
(out/'schedule-comparison.json').write_text(json.dumps(dict(rows=stats,strict_admission=all(r['separated'] for r in stats)),indent=2)+'\n')
