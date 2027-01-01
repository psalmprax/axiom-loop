"""Feedback-guided common X/Z physical remapping, calibrated simulation."""
from adaptive_campaign import *
from joint_search import route_network,lower,native,resources,save,audit_counts
from qiskit_aer import AerSimulator
from qiskit import qpy
from qwp_adaptive_control import MultiProbeFilter
import io,lzma
from fractions import Fraction

E=12;B=12;S=4096;P=256
def choose_layouts():
    data=load_joint();win=next(r["name"] for r in data["comparisons"] if r["strict_admission"])
    r=next(r for r in data["training"] if r["name"]==win);mapped=set(r["mapping"])
    eligible=[a for a in data["training"] if a["code"] is None and not mapped.intersection(a["mapping"]) and max(v["resources"]["ecr"] for v in a["bases"].values())<=1.15*max(v["resources"]["ecr"] for v in r["bases"].values())]
    if not eligible:raise ValueError("no bounded disjoint alternate")
    alt=min(eligible,key=lambda a:(sum(sum(z["failures"]) for z in a["bases"].values()),a["name"]))
    return r,alt
def save_binary(name,src,qc):
    root=HERE/"binaries";root.mkdir(exist_ok=True)
    b=root/f"{name}.qpy.xz";s=root/f"{name}.stim";m=io.BytesIO();qpy.dump(qc,m);raw=m.getvalue()
    b.write_bytes(lzma.compress(raw));s.write_text(str(src)+"\n")
    return dict(binary=b.name,source=s.name,compressed_sha256=hashlib.sha256(b.read_bytes()).hexdigest(),qpy_sha256=hashlib.sha256(raw).hexdigest(),source_sha256=hashlib.sha256(s.read_bytes()).hexdigest())
def prepare(cfgs=None, prefix="layout"):
    cfgs=choose_layouts() if cfgs is None else cfgs;net=route_network(1,0,50000)
    sites=[set(c["mapping"]) for c in cfgs];census=[];d=[];marginals=[];risks=np.zeros((len(cfgs),2,4));circuits=[];transfer=[]
    for a,cfg in enumerate(cfgs):
        for bi,b in enumerate("xz"):
            src=native(b,3);qc=lower(src,cfg["mapping"],net,cfg["policy"]);c=convert(qc,src)
            val=audit_counts(src,AerSimulator(method="stabilizer",max_parallel_threads=1).run(qc,shots=128,seed_simulator=171300).result().get_counts())
            if val["raw_syndrome_shots"] or val["raw_observable_flips"]:raise ValueError("ideal route")
            rec=dict(layout=a,name=cfg["name"],basis=b,resources=resources(qc),ideal=val,**save_binary(f"{prefix}-{a}-{b}",src,qc))
            # same physical hotspot identities for both layouts
            bank=[c,hot(c,sites[0],gate=1.8,readout=1.5),hot(c,sites[1],gate=1.8,readout=1.5),scaled(c,1.25)]
            hold=[hot(c,sites[0],gate=1.5,readout=1.25,uniform=1.08),hot(c,sites[1],gate=1.5,readout=1.25,uniform=1.08),hot(c,set(sorted(sites[0])[::2])|set(sorted(sites[1])[1::3]),gate=1.8,readout=1.3),scaled(c,1.13)]
            chosen=list(range(10));states=[];p=[];w=None
            for j,cc in enumerate(bank):
                ll,_,n,o=signatures(cc);assert n==24 and o==1
                if w is None:w=IncrementalWalsh(n,ll)
                else:w.replace(ll)
                states.append(w.transform(1));p.append(w.transform(0,chosen))
            # Expected loss of fixed equal-prior mixture decision per regime.
            # Its weighted expectation is an upper bound on fitted mixture Bayes loss.
            avg=sum(states)/len(states);decision=np.where(avg<0,-1.,1.)
            for j,v in enumerate(states):risks[a,bi,j]=(1-float(np.dot(decision,v)))/2
            del avg,decision
            rec["risk"]=risks[a,bi].tolist();census.append(rec);d.append(states);marginals.append(np.array(p));circuits.append(bank);transfer.append(hold)
            print("portfolio bank",a,b,rec["resources"],rec["risk"],flush=True)
    return cfgs,census,d,marginals,risks,circuits,transfer
def panel(circuits,signs,likelihood,risks,panelid):
    risk=risks.mean(axis=1);rows=[];fixed=int(np.mean(risk,axis=1).argmin())
    for e in range(E):
        rng=np.random.default_rng(20270118000+panelid*1000+e)
        f=MultiProbeFilter(likelihood);previous=0;regime=int(rng.integers(4));epochs=[]
        for k in range(B):
            if k and rng.random()<.30:regime=int(rng.integers(4))
            probes=[];truth=[];indexes=[];seed=20270120000+panelid*100000+e*1000+k*10
            for i,models in enumerate(circuits):
                ds,y=models[regime].compile_detector_sampler(seed=seed+i).sample(P+S,separate_observables=True)
                probes.append(ix(ds[:P],list(range(10))));truth.append(y[P:,0]);indexes.append(ix(ds[P:]))
            weights=f.update(probes);selected,loss=f.choose(risk,previous);previous=selected
            fs=np.zeros((2,2),dtype=np.int64)
            for i in range(4):
                v=np.stack([m[indexes[i]] for m in signs[i]])
                fs[i//2,i%2]=np.sum((weights@v<0)!=truth[i])
            epochs.append(dict(regime=regime,seed=seed,selected=selected,weights=weights.tolist(),fixed_reference=fs[0].tolist(),fixed_alternate=fs[1].tolist(),adaptive=fs[selected].tolist(),predicted_loss=loss.tolist()))
        rows.append(dict(episode=e,epochs=epochs))
    result=dict(panel="matched" if panelid==0 else "transfer",shots_per_basis=E*B*S,pilot_shots=E*B*P*4,model_selected_fixed=fixed,baselines={},comparisons=[],switches=sum(sum(a["selected"]!=b["selected"] for a,b in zip(r["epochs"],r["epochs"][1:])) for r in rows),selected_layout_counts=np.bincount([v["selected"] for r in rows for v in r["epochs"]],minlength=2).tolist())
    for key in ("fixed_reference","fixed_alternate","adaptive"):
        result["baselines"][key]=np.sum([r[key] for e in rows for r in e["epochs"]],axis=0).tolist()
    for b in range(2):
        gains=[sum(r["fixed_reference"][b]-r["adaptive"][b] for r in e["epochs"]) for e in rows];wins=sum(x>0 for x in gains);losses=sum(x<0 for x in gains)
        result["comparisons"].append(dict(basis="xz"[b],gains=gains,wins=wins,losses=losses,p=float(binomtest(wins,wins+losses,.5,alternative="greater").pvalue) if wins+losses else 1.))
    return result,rows
def main():
    cfgs,census,signs,like,risks,circs,hold=prepare();out=dict(scope="historical device replay, synthetic regional drift, common layout both bases",plan_sha256=hashlib.sha256((HERE/"PORTFOLIO_PLAN.md").read_bytes()).hexdigest(),layouts=census,panels=[])
    for i,c in enumerate((circs,hold)):
        p,rows=panel(c,signs,like,risks,i);parts=[]
        for e in rows:
            f=HERE/"evidence"/f"portfolio-{i}-{e['episode']:02}.json";raw=(json.dumps(e,separators=(",",":"))+"\n").encode();f.write_bytes(raw);parts.append(dict(file=f.name,sha256=hashlib.sha256(raw).hexdigest()))
        out["panels"].append(dict(p,episodes=parts));print("portfolio",p,flush=True)
        for bi,b in enumerate("xz"):
            p.setdefault("average_ecr",{})[b]=float(sum(p["selected_layout_counts"][j]*census[j*2+bi]["resources"]["ecr"] for j in range(2))/sum(p["selected_layout_counts"]))
        (HERE/"evidence/portfolio.json").write_text(json.dumps(out,indent=2))
    out["strict_admission"]=all(r["p"]<=.05/4 and sum(r["gains"])>0 for p in out["panels"] for r in p["comparisons"])
    (HERE/"evidence/portfolio.json").write_text(json.dumps(out,indent=2))
if __name__=="__main__":main()
