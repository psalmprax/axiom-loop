"""Fresh common architecture confirmation and distance-4 resource witness."""
from joint_search import *
from receipts import load_joint
from code_design import trial
def confirm(out):
    data=load_joint()
    admitted=[r for r in data["comparisons"] if r["strict_admission"]]
    require(len(admitted)==1,"freeze only tested strict candidate");name=admitted[0]["name"]
    rows=[]
    for arm in ("incumbent-pair",name):
        for b in "xz":
            r=next(r for r in data["final"] if (r["name"],r["basis"])==(arm,b))
            qc=read_binary(BIN/r["binary"]);src=stim.Circuit.from_file(str(BIN/r["source"]));c=convert(qc,src)
            ll,_,n,o=signatures(c);mat,dec,dist=posterior(ll,n,o);del mat
            rr=[]
            for j,label in enumerate(LABELS):
                seed=20270113033+j*271+(b=="z")*101;shots=131072
                ds,y=model(c,qc,label).compile_detector_sampler(seed=seed).sample(shots,separate_observables=True)
                f=int(np.count_nonzero(dec[np.asarray(masks(ds),dtype=np.int64)]!=y[:,0]))
                rr.append(dict(profile=label,shots=shots,failures=f,seed=seed))
            rows.append(dict(name=arm,basis=b,resources=resources(qc),rows=rr))
            print("confirm",arm,b,[x["failures"] for x in rr],flush=True)
    stats=[]
    for b in "xz":
        a=next(r for r in rows if r["name"]=="incumbent-pair" and r["basis"]==b);c=next(r for r in rows if r["name"]==name and r["basis"]==b)
        for x,y in zip(a["rows"],c["rows"]):
            n=x["shots"];u=x["failures"];v=y["failures"];lo=float(beta.ppf(.05/16,u,n-u+1));hi=float(beta.ppf(1-.05/16,v+1,n-v))
            stats.append(dict(basis=b,profile=x["profile"],baseline_lower=lo,candidate_upper=hi,separated=hi<lo))
    result=dict(scope="fresh frozen common X/Z layout comparison against stronger basis-specific R11/R12 incumbents; historical calibration model only",rows=rows,comparisons=stats,strict_admission=all(r["separated"] for r in stats))
    out.write_text(json.dumps(result,indent=2))
    return result

def distance4(out):
    data=load_joint()
    candidates=[r for r in data["training"] if r["code"] and min(r["code"]["dx"],r["code"]["dz"])>=4]
    # Frozen resource selection independent of the prior noisy test.
    winner=min(candidates,key=lambda r:(sum(x["resources"]["ecr"] for x in r["bases"].values()),sum(x["resources"]["qubits"] for x in r["bases"].values()),r["name"]))
    code=winner["code"];verify_css_exact(code["n"],code["sx"],code["sz"],1,code["dx"],code["dz"])
    net=route_network(1,0,50000)
    old=json.loads((ROOT/"r12/evidence/geometry-panel.json").read_text())
    sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    rows=[]
    for b in "xz":
        ref=next(r for r in old if r["name"]=="orbit-13" and r["basis"]==b)
        ancestors=[("r12-d4",scheduled(ref["code"],b,ref["schedule"]["layers"]),read_binary(R12BIN/f"orbit-13-{b}.qpy.xz"))]
        src=source(code,b);qc=lower(src,winner["mapping"],net,winner["policy"])
        ancestors.append(("r13-d4-core",src,qc))
        for name,src,qc in ancestors:
            val=audit_counts(src,sim.run(qc,shots=128,seed_simulator=134999).result().get_counts());require(val["raw_syndrome_shots"]==val["raw_observable_flips"]==0,"ideal replay")
            files=save(name+"-"+b,src,qc)
            c=convert(qc,src)
            # Same BP-OSD procedure and sample count for both arms. Every
            # invalid syndrome counts as failure. No certificate of FT distance.
            r=trial(c,1024,20270113199+(b=="z")*101,("nominal","correlated"))
            rec=dict(name=name,basis=b,resources=resources(qc),ideal=val,rows=r,**files)
            rows.append(rec);out.write_text(json.dumps(dict(scope="resource-selected distance-4 core, independent BP-OSD sample comparison; no circuit-level distance assertion",code=code,winner=winner["name"],rows=rows),indent=2));print("d4",name,b,rec["resources"],r,flush=True)
if __name__=="__main__":
    confirm(HERE/"evidence/confirm.json");distance4(HERE/"evidence/d4.json")
