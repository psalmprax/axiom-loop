"""Causal syndrome-only decoder co-design on the actual R13 X/Z circuits."""
from pathlib import Path
import sys,json,time,hashlib,math
from collections import Counter
import numpy as np
from scipy.stats import binomtest
import stim
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"r13"))
from joint_search import read_binary,convert,model,signatures
from physical_search import stress
from receipts import load_joint
from campaign import scaled
from axiom_gtc.hardware_posterior import posterior
from axiom_gtc.qwp_signed_posterior import IncrementalWalsh,canonical
from axiom_gtc.hardware_mass_bound import projected_locations,quantize,dense_lower,dense_claim
from apedp_dyn.nexus_hardware_r11 import verify_dense_mass
from qwp_adaptive_control import RegimeFilter

BASIS="xz";N_EPS=12;EPOCHS=16;PILOT=256;SHOTS=4096
BANK=("nominal","global","gate-hot","readout-hot","overlap")
POLICIES=("r13_nominal","static_mix","pilot_hard","pilot_soft")
def hot(c,sites,gate=1.,readout=1.,uniform=1.):
    out=stim.Circuit()
    noise={"DEPOLARIZE1","DEPOLARIZE2","PAULI_CHANNEL_1","PAULI_CHANNEL_2","X_ERROR","Y_ERROR","Z_ERROR","E"}
    for op in c.flattened():
        if op.name not in noise:out.append(op);continue
        targets=op.targets_copy();k=2 if op.name in ("DEPOLARIZE2","PAULI_CHANNEL_2") else 1
        if op.name=="E":k=len(targets)
        for i in range(0,len(targets),k):
            ts=targets[i:i+k];affected=any(t.value in sites for t in ts)
            factor=uniform*(readout if affected and op.name=="X_ERROR" else gate if affected and op.name=="DEPOLARIZE2" else 1.)
            args=[p*factor for p in op.gate_args_copy()]
            if sum(args)>1:raise ValueError("invalid synthetic noise")
            out.append(op.name,ts,args)
    return out
def profiles(c,qc):
    q=Counter(t.value for op in c if op.name=="CX" for t in op.targets_copy())
    active=[i for i,_ in q.most_common()]
    if len(active)<8:raise ValueError("hotspot scope")
    a=set(active[:4]);b=set(active[4:8])
    bank=[c,scaled(c,1.25),hot(c,a,gate=2.25),hot(c,a,readout=2.25),stress(c,qc,.005)]
    unseen=[hot(c,b,gate=1.8,readout=1.4,uniform=1.05),scaled(c,1.12),hot(c,a,gate=1.55,readout=1.5),hot(c,b,readout=2.0),stress(c,qc,.008)]
    return bank,unseen,sorted(a),sorted(b)
def ix(ds,chosen=None):
    if chosen is not None:ds=ds[:,chosen]
    return np.sum(ds.astype(np.uint32)<<np.arange(ds.shape[1],dtype=np.uint32),axis=1,dtype=np.uint32)
def sgn(d):return d<0
def elapsed(fn):
    t=time.perf_counter();v=fn();return v,time.perf_counter()-t
def prep(c,qc,chosen,b):
    bank,unseen,site,other=profiles(c,qc);signs=[];like=[];stats=[];state=None
    for j,cc in enumerate(bank):
        ll,_,n,o=signatures(cc);assert n==24 and o==1
        if j==0:
            # Referee R13 reference. Comparison uses the same fault locations.
            (mat,old,info),base_time=elapsed(lambda:posterior(ll,n,o))
            baseline_diff=mat[0]-mat[1];del mat
            t=time.perf_counter();state=IncrementalWalsh(n,ll);upd=time.perf_counter()-t
            delta_stats=dict(changed_locations=len(ll),unique_recomputed=len(state.cache),total_locations=len(ll))
        else:
            delta_stats,upd=elapsed(lambda:state.replace(ll))
        diff,st=elapsed(lambda:state.transform(1))
        prob=state.transform(0,chosen)
        if j==0:
            max_error=float(np.max(np.abs(diff-baseline_diff)));risk_error=abs((1-np.abs(diff).sum())/2-info["modeled_bayes_failure"])
            disagreements=int(np.count_nonzero(sgn(diff)!=old))
            # Near-zero ties cannot constitute a nontrivial probability disagreement.
            bad=int(np.count_nonzero((sgn(diff)!=old)&(np.abs(baseline_diff)>1e-12)))
            if max_error>1e-10 or risk_error>1e-8 or bad:raise ValueError("full posterior discrepancy")
            reference=dict(cpu_wall_seconds=base_time,states=info["states"],max_mass_difference=max_error,risk_difference=risk_error,decision_disagreements=disagreements,nontrivial_disagreements=bad)
            del baseline_diff,old
        # exact marginal decision certificate using independently verified lower mass
        q=quantize(projected_locations(ll,n,chosen),1<<31);mass=dense_lower(q,len(chosen)+1,1<<31)
        pd=state.transform(1,chosen);decision=sgn(pd).astype(np.uint8)
        claim=dense_claim(mass,decision,1<<31);verify_dense_mass(ll,n,chosen,q,decision,1<<31,claim)
        # Compare float signed marginal with integer retained-mass envelope.
        m=1<<len(chosen);v=(mass[:m]-mass[m:])/(1<<31);loss=1-int(mass.sum())/(1<<31)
        if np.max(abs(v-pd))>loss+1e-10:raise ValueError("independent marginal enclosure")
        signs.append(diff);like.append(prob)
        stats.append(dict(profile=BANK[j],update_seconds=upd,transform_seconds=st,states=len(diff),**delta_stats,proof_bound=claim,modeled_bayes_failure=(1-float(np.abs(diff).sum()))/2))
        print("bank",b,BANK[j],stats[-1],flush=True)
    return bank,unseen,signs,np.array(like),dict(reference=reference,bank=stats,hot_sites=site,heldout_hot_sites=other,chosen=chosen)
def panel(circuits,signs,likelihood,chosen,b,panel_id):
    rows=[];action_rows=[]
    for e in range(N_EPS):
        rng=np.random.default_rng(20270114000+panel_id*10000+(b=="z")*1000+e)
        f=RegimeFilter(likelihood);regime=int(rng.integers(len(circuits)));prior=None;dwell=0
        episode=dict(episode=e,epochs=[])
        for epoch in range(EPOCHS):
            if epoch and rng.random()<.30:regime=int(rng.integers(len(circuits)))
            seed=20270115000+panel_id*100000+(b=="z")*10000+e*100+epoch
            ds,y=circuits[regime].compile_detector_sampler(seed=seed).sample(PILOT+SHOTS,separate_observables=True)
            weights=f.update(ix(ds[:PILOT],chosen));a=f.advisory(prior,dwell=dwell);new=a["action"];dwell=0 if new!=prior else dwell+1;prior=new
            ids=ix(ds[PILOT:]);truth=y[PILOT:,0]
            vals=np.stack([v[ids] for v in signs]);pred=np.stack([sgn(vals[0]),sgn(vals.mean(axis=0)),sgn(vals[weights.argmax()]),sgn(weights@vals)])
            wrong=pred!=truth;fail=wrong.sum(axis=1).tolist()
            # paired comparison for soft vs static, split by episode not by shot
            episode["epochs"].append(dict(regime=regime,seed=seed,failures=dict(zip(POLICIES,fail)),soft_only_wrong=int(np.sum(wrong[3]&~wrong[1])),static_only_wrong=int(np.sum(wrong[1]&~wrong[3])),weights=weights.tolist(),advisory=new,request_recalibration=a["request_recalibration"]))
        rows.append(episode)
    totals={k:sum(r["failures"][k] for e in rows for r in e["epochs"]) for k in POLICIES}
    gains=[sum(r["failures"]["static_mix"]-r["failures"]["pilot_soft"] for r in e["epochs"]) for e in rows]
    wins=sum(v>0 for v in gains);losses=sum(v<0 for v in gains)
    p=float(binomtest(wins,wins+losses,.5,alternative="greater").pvalue) if wins+losses else 1.
    print("panel",b,panel_id,totals,"episode wins",wins,losses,"p",p,flush=True)
    return dict(basis=b,panel="matched" if panel_id==0 else "transfer",shots=N_EPS*EPOCHS*SHOTS,pilot_shots=N_EPS*EPOCHS*PILOT,totals=totals,episode_gains=gains,wins=wins,losses=losses,p=p,episodes=rows)
def run(out):
    joint=load_joint();win=next(r["name"] for r in joint["comparisons"] if r["strict_admission"])
    result=dict(scope="historical Sherbrooke R13 calibration, declared synthetic drifting channels, no physical measurements",model_bank=list(BANK),policies=list(POLICIES),plan_sha256=hashlib.sha256((HERE/"PLAN.md").read_bytes()).hexdigest(),bases=[],panels=[])
    for b in BASIS:
        rec=next(r for r in joint["final"] if (r["name"],r["basis"])==(win,b))
        base=HERE.parent/"r13/binaries";qc=read_binary(base/rec["binary"]);src=stim.Circuit.from_file(str(base/rec["source"]));c=convert(qc,src)
        chosen=rec["chosen"][:10]
        bank,unseen,signs,like,stats=prep(c,qc,chosen,b)
        result["bases"].append(dict(basis=b,source_sha256=rec["source_sha256"],qpy_sha256=rec["qpy_sha256"],**stats))
        for pi,circs in enumerate((bank,unseen)):
            panel_result=panel(circs,signs,like,chosen,b,pi)
            episodes=panel_result.pop("episodes")
            # individual replay details stored separately to avoid oversized receipts
            name=f"episodes-{b}-{pi}";parts=[]
            for e in episodes:
                file=out.parent/f"{name}-{e['episode']:02}.json";raw=(json.dumps(e,separators=(",",":"))+"\n").encode();file.write_bytes(raw);parts.append(dict(file=file.name,sha256=hashlib.sha256(raw).hexdigest()))
            result["panels"].append(dict(panel_result,episodes=parts));out.write_text(json.dumps(result,indent=2))
        del signs,like
    result["strict_admission"]=all(p["p"]<=.05/4 and p["totals"]["pilot_soft"]<p["totals"]["static_mix"] for p in result["panels"])
    out.write_text(json.dumps(result,indent=2));return result
if __name__=="__main__":run(HERE/"evidence/adaptive.json")
