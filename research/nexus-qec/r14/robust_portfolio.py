"""Model-screened alternate layout with conservative two-basis feedback."""
from portfolio import *
from qwp_adaptive_control import MultiProbeFilter
from collections import Counter

def select():
    data=load_joint();ref=next(r for r in data["training"] if r["name"]==next(k["name"] for k in data["comparisons"] if k["strict_admission"]));sites=set(ref["mapping"])
    candidates=[r for r in data["training"] if r["code"] is None and not sites.intersection(r["mapping"]) and max(v["resources"]["ecr"] for v in r["bases"].values())<=1.25*168]
    net=route_network(1,0,50000);records=[];refs=[];srcs={b:native(b,3) for b in "xz"};chosen={}
    for b in "xz":
        chosen[b]=next(r["chosen"] for r in data["final"] if (r["name"],r["basis"])==(ref["name"],b))
        c=convert(lower(srcs[b],ref["mapping"],net,ref["policy"]),srcs[b])
        cc=hot(c,sites,gate=1.8,readout=1.5);l,_,n,o=signatures(cc);a=IncrementalWalsh(n,l).transform(1);refs.append((1-float(np.abs(a).sum()))/2)
    for r in candidates:
        v=[]
        for b in "xz":
            c=convert(lower(srcs[b],r["mapping"],net,r["policy"]),srcs[b]);l,_,n,o=signatures(c);a=IncrementalWalsh(n,l).transform(1,chosen[b]);v.append((1-float(np.abs(a).sum()))/2)
        records.append(dict(name=r["name"],projected=v))
    finalists=sorted(records,key=lambda r:max(r["projected"][i]-refs[i] for i in range(2)))[:3]
    for f in finalists:
        r=next(r for r in candidates if r["name"]==f["name"]);v=[]
        for b in "xz":
            c=convert(lower(srcs[b],r["mapping"],net,r["policy"]),srcs[b]);l,_,n,o=signatures(c)
            a=IncrementalWalsh(n,l).transform(1);v.append((1-float(np.abs(a).sum()))/2)
        f["full"]=v
    alt=min(finalists,key=lambda r:max(r["full"][i]-refs[i] for i in range(2)))
    print("robust selection",refs,records,alt,flush=True)
    return (ref,next(r for r in candidates if r["name"]==alt["name"])),dict(ref_hot=refs,screen=records,selected=alt["name"])
def deviance(count,prob):
    # likelihood discrepancy, zero bins contribute zero; log floor explicit
    p=np.maximum(prob,1e-300);x=np.asarray(count);n=x.sum(axis=-1,keepdims=True)
    return 2*np.sum(x*np.log(np.maximum(x,1)/(n*p)),axis=-1)
def calibrate(likelihood,pilot=1024):
    rng=np.random.default_rng(2027012160);threshold=[]
    for j in range(4):
        vals=np.zeros(1024)
        for a in likelihood:
            p=np.maximum(a[j],0);p/=p.sum();x=rng.multinomial(pilot,p,size=len(vals));vals+=deviance(x,p)
        threshold.append(float(np.quantile(vals,.99,method="higher")))
    return threshold
def panel(circuits,signs,likelihood,risks,panelid,thresholds,eps_n=12,seed_offset=0):
    P=1024;epochs_n=12;shot=4096;risk=risks.mean(axis=1);rows=[]
    for e in range(eps_n):
        f=MultiProbeFilter(likelihood);rng=np.random.default_rng(20270122000+panelid*1000+e+seed_offset);regime=int(rng.integers(4));previous=0;epochs=[]
        for k in range(epochs_n):
            if k and rng.random()<.30:regime=int(rng.integers(4))
            probes=[];truth=[];indexes=[];seed=20270124000+panelid*100000+e*1000+k*10+seed_offset
            for i,models in enumerate(circuits):
                ds,y=models[regime].compile_detector_sampler(seed=seed+i).sample(P+shot,separate_observables=True)
                probes.append(ix(ds[:P],list(range(10))));truth.append(y[P:,0]);indexes.append(ix(ds[P:]))
            weights=f.update(probes);sel,_=f.choose(risk,previous);previous=sel;reg=int(weights.argmax())
            discrepancy=sum(float(deviance(np.bincount(v,minlength=1024),a[reg])) for v,a in zip(probes,likelihood))
            gains=(risks[0]-risks[1])@weights
            chosen=1 if sel==1 and max(weights)>=.995 and min(gains)>=.015 and discrepancy<=thresholds[reg] else 0
            fs=np.zeros((2,2),dtype=np.int64)
            for i in range(4):
                v=np.stack([m[indexes[i]] for m in signs[i]])
                fs[i//2,i%2]=np.sum((weights@v<0)!=truth[i])
            epochs.append(dict(seed=seed,regime=regime,unguarded=sel,guarded=chosen,posterior=weights.tolist(),deviance=discrepancy,gains=gains.tolist(),fixed=fs[0].tolist(),adaptive=fs[sel].tolist(),robust=fs[chosen].tolist()))
        rows.append(dict(episode=e,epochs=epochs))
    result=dict(panel="matched" if panelid==0 else "transfer",shots_per_basis=eps_n*epochs_n*shot,pilot_shots=eps_n*epochs_n*P*4,counts={},comparisons=[],switch_counts={key:sum(v[key] for r in rows for v in r["epochs"]) for key in ("unguarded","guarded")})
    for key in ("fixed","adaptive","robust"):result["counts"][key]=np.sum([r[key] for e in rows for r in e["epochs"]],axis=0).tolist()
    for b in range(2):
        gains=[sum(r["fixed"][b]-r["robust"][b] for r in e["epochs"]) for e in rows];wins=sum(x>0 for x in gains);losses=sum(x<0 for x in gains)
        result["comparisons"].append(dict(basis="xz"[b],gains=gains,wins=wins,losses=losses,p=float(binomtest(wins,wins+losses,.5,alternative="greater").pvalue) if wins+losses else 1.))
    return result,rows
def main():
    cfgs,screen=select();cfgs,census,signs,like,risks,circs,hold=prepare(cfgs,"robust")
    # distinct transfer perturbations on real physical sites, nominal is bank[0].
    sites=[set(c["mapping"]) for c in cfgs]
    transfer=[[hot(c[0],sites[0],gate=1.62,readout=1.35),hot(c[0],sites[1],gate=1.68,readout=1.4),hot(c[0],set(sorted(sites[0])[1::3])|set(sorted(sites[1])[::2]),gate=1.75,readout=1.45),scaled(c[0],1.18)] for c in circs]
    thresholds=calibrate(like);result=dict(scope="historical device; synthetic regimes; guarded common layout",plan_sha256=hashlib.sha256((HERE/"ROBUST_PLAN.md").read_bytes()).hexdigest(),screen=screen,layouts=census,deviance_thresholds=thresholds,panels=[])
    for i,c in enumerate((circs,transfer)):
        p,rows=panel(c,signs,like,risks,i,thresholds);parts=[]
        for e in rows:
            f=HERE/"evidence"/f"robust-{i}-{e['episode']:02}.json";raw=(json.dumps(e,separators=(",",":"))+"\n").encode();f.write_bytes(raw);parts.append(dict(file=f.name,sha256=hashlib.sha256(raw).hexdigest()))
        result["panels"].append(dict(p,episodes=parts));print("robust",p,flush=True);(HERE/"evidence/robust.json").write_text(json.dumps(result,indent=2))
    result["strict_admission"]=all(r["p"]<=.05/4 and sum(r["gains"])>0 for p in result["panels"] for r in p["comparisons"])
    (HERE/"evidence/robust.json").write_text(json.dumps(result,indent=2))
if __name__=="__main__":main()
