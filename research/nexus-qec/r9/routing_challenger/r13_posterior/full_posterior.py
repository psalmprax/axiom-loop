"""Frozen actual 141 vs 144 common R13 remapping, same full categorical
posterior and identical measurement-noise contract on both. Nominal
Bayes decision reconstructed by existing AXIOM-GTC Walsh implementation.
Independent exact fault signature support and direct small-margin convolution
cross-check; no profile-specific fitting and no sample labels in decoder.
Fresh heldout seed 18623719, 131072 shots per basis/profile/arm.
"""
from pathlib import Path
import json,sys,hashlib,time,gc
import numpy as np
from qiskit import qpy
from qiskit_aer import AerSimulator
import stim
from scipy.stats import beta
from physical_search import model,LABELS,resources
from snapshot import audit_counts,check_target,build_target,timed_idle
from hardware import decoder
from routed_stim import convert
from faults import signatures,masks
from axiom_gtc.hardware_posterior import posterior
import snapshot as snap
out=Path(sys.argv[1]);prior=Path(sys.argv[2]);candidate=Path(sys.argv[3])
r13=snap.HERE.parent/'r13/binaries'
profiles=tuple(LABELS)+('synthetic_zz_original',)
shots=131072;holdout=18623719

def correlated(c):
    ans=stim.Circuit()
    for op in c.flattened():
        ans.append(op)
        if op.name=='CX':
            ts=op.targets_copy()
            for a,b in zip(ts[::2],ts[1::2]):
                ans.append("CORRELATED_ERROR",[stim.target_z(a.value),stim.target_z(b.value)],.0005)
    return ans
def direct_marginal(locations,n,obs,table):
    # Fixed spread 10 detector coordinates, independent of failure labels.
    keep=list(dict.fromkeys(np.linspace(0,n-1,min(10,n),dtype=int).tolist()))+list(range(n,n+obs))
    N=1<<len(keep);ix=np.arange(N,dtype=np.int64)
    def project(x):return sum(((x>>q)&1)<<i for i,q in enumerate(keep))
    p=np.zeros(N);p[0]=1.
    for loc in locations:
        dist={}
        for mask,prob in loc:
            k=project(mask);dist[k]=dist.get(k,0.)+float(prob)
        q=(1-sum(dist.values()))*p
        for k,prob in dist.items():q+=prob*p[ix^k]
        p=q
    # NumPy axes are reversed binary significance; sum unkept axes.
    full=table.reshape((2,)*(n+obs))
    drop=tuple(n+obs-1-i for i in range(n+obs) if i not in keep)
    q=full.sum(axis=drop).reshape(-1)
    err=float(np.max(np.abs(p-q)));l1=float(np.abs(p-q).sum())
    assert err<1e-10 and l1<1e-9,(err,l1)
    return dict(kept=keep,states=N,max_abs=err,l1=l1,mass=float(p.sum()))
def intervals(f):
    a=.05/(2*len(profiles)*2)
    return dict(lower=float(beta.ppf(a,f,shots-f+1)) if f else 0.,upper=float(beta.ppf(1-a,f+1,shots-f)) if f<shots else 1.)
def physical_metric(qc):
    return dict(**resources(qc),idle_active_wire_ns=timed_idle(qc,False)[1]['idle_active_wire_ns'])
def sample(c,qc,src,dec,b,arm):
    ref=decoder(src);ans={}
    for j,label in enumerate(profiles):
        case=correlated(c) if label=='synthetic_zz_original' else model(c,qc,label)
        seed=holdout+j*271+(b=='z')*101
        sampler=case.compile_detector_sampler(seed=seed)
        f=rf=0;paired={'posterior_only_fail':0,'reference_only_fail':0}
        for _ in range(shots//8192):
            ds,y=sampler.sample(8192,separate_observables=True)
            truth=y[:,0]
            key=np.asarray(masks(ds),dtype=np.int64)
            a=dec[key]!=truth
            r=ref.decode_batch(ds)[:,0]!=truth
            f+=int(np.count_nonzero(a));rf+=int(np.count_nonzero(r))
            paired['posterior_only_fail']+=int(np.count_nonzero(a&~r));paired['reference_only_fail']+=int(np.count_nonzero(~a&r))
        ans[label]=dict(shots=shots,seed=seed,posterior_failures=f,reference_failures=rf,posterior_rate=f/shots,reference_rate=rf/shots,posterior_interval=intervals(f),reference_interval=intervals(rf),paired_discordance=paired)
        print(arm,b,label,f,rf,flush=True)
    return ans

results={}
for b in 'xz':
    src=stim.Circuit((r13/f'rot-13-0-0-{b}.stim').read_text())
    for arm,p in [('incumbent144',prior/f'rot-13-0-0-{b}-exact3.qpy'),('candidate141',candidate/f'resource141-{b}.qpy')]:
        with p.open('rb') as f:qc,=qpy.load(f)
        assert check_target(qc,build_target())
        r=audit_counts(src,AerSimulator(method='stabilizer',max_parallel_threads=1).run(qc,shots=4096,seed_simulator=257019+(b=='z')).result().get_counts())
        assert r['raw_syndrome_shots']==r['raw_observable_flips']==0
        c=convert(qc,src);ideal=c.without_noise();ideal.detector_error_model()
        ds,y=ideal.compile_detector_sampler(seed=82193).sample(4096,separate_observables=True)
        assert not np.any(ds) and not np.any(y)
        ll,counter,n,o=signatures(c)
        start=time.monotonic();matrix,dec,dist=posterior(ll,n,o);elapsed=time.monotonic()-start
        margin=direct_marginal(ll,n,o,matrix)
        dec_sha=hashlib.sha256(dec.tobytes()).hexdigest()
        del matrix;gc.collect()
        rows=sample(c,qc,src,dec,b,arm)
        results[arm+'-'+b]=dict(qpy_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),resources=physical_metric(qc),ideal=r,locations=len(ll),alternatives=sum(len(x) for x in ll),unique_signatures=len(counter),bayes=dist,bayes_cpu_seconds=elapsed,decision_sha256=dec_sha,direct_margin=margin,profiles=rows)
        (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
        # Compressed decisions are optional; reproducible from QPY/manifest.
        del dec;gc.collect()
stats=[]
for b in 'xz':
    a=results['incumbent144-'+b];c=results['candidate141-'+b]
    for label in profiles:
        old=a['profiles'][label];new=c['profiles'][label]
        stats.append(dict(basis=b,profile=label,incumbent=old['posterior_failures'],candidate=new['posterior_failures'],direct_bayes_failure_inc=a['bayes']['modeled_bayes_failure'],direct_bayes_failure_cand=c['bayes']['modeled_bayes_failure'],separated=new['posterior_interval']['upper']<old['posterior_interval']['lower']))
(out/'comparison.json').write_text(json.dumps(dict(rows=stats,strict_admission=all(r['separated'] for r in stats)),indent=2)+'\n')
