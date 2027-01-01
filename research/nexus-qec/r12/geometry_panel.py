"""Compile actually discovered distance-4 / sparse distance-3 geometry witnesses."""
from physical_search import *
from code_design import edges,scheduled
from scientia_x.hardware_extraction import discover
from apedp_dyn.nexus_hardware_r11 import verify_schedule,verify_css_exact
from axiom_gtc import hardware_joint_search as g
from projected_bound import choose
from axiom_gtc.hardware_mass_bound import projected_locations,quantize,dense_lower,dense_claim
from apedp_dyn.nexus_hardware_r11 import verify_dense_mass
from fractions import Fraction
def measure(c,qc,shots=8192):
    chosen=choose(c,12);dec=None;rows=[]
    for j in (0,2,3):
        label=LABELS[j];cc=model(c,qc,label);ll,_,n,o=signatures(cc);assert o==1
        q=quantize(projected_locations(ll,n,chosen),1<<31);mass=dense_lower(q,len(chosen)+1,1<<31);m=1<<len(chosen)
        if dec is None:dec=(mass[m:]>mass[:m]).astype(np.uint8)
        claim=dense_claim(mass,dec,1<<31);verify_dense_mass(ll,n,chosen,q,dec,1<<31,claim)
        ds,y=cc.compile_detector_sampler(seed=121291+j*317).sample(shots,separate_observables=True)
        a=np.sum(ds[:,chosen].astype(np.int64)<<np.arange(len(chosen)),axis=1)
        rows.append(dict(profile=label,shots=shots,failures=int(np.sum(dec[a]!=y[:,0])),failure_upper=float(Fraction(claim["failure_upper"]))))
    return rows
def run(summary,out):
    codes=[]
    for n,d in ((9,3),(13,4)):
        code=min((c for c in summary["candidates"] if c["n"]==n and min(c["dx"],c["dz"])>=d),key=lambda c:(c["edges"],c["degree"],c["rank"]))
        code=g.certify(code);verify_css_exact(n,code["sx"],code["sz"],1,code["dx"],code["dz"]);codes.append(code)
    sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    results=[]
    for b in "xz":
        qc=read_binary(BIN/f"r11-{b}.qpy" if (BIN/f"r11-{b}.qpy").exists() else BIN/f"r11-{b}.qpy.xz");c=convert(qc,native(b,3));results.append(dict(name="r11",basis=b,resources=resources(qc),rows=measure(c,qc)))
    for code in codes:
        n=code["n"];e=edges(code);total=2*n-1
        s=discover(total,e,8192,121200+n);verify_schedule(total,e,s["layers"])
        src=scheduled(code,"x",s["layers"]);ideal,_=qiskit_circuit(src)
        es=interactions(ideal);net=route_network(1,0,50000)
        ids,_,paths,count,quality=net
        # Independently seeded, clustered layout starts, both resource objectives.
        import random
        candidates=[]
        for seed in (12191,12791,12991):
            rng=random.Random(seed);root=ids[seed%len(ids)]
            near=sorted(ids,key=lambda x:(len(paths[root,x]) if x!=root else 0,x))[:total];rng.shuffle(near)
            for costs in (count,quality):
                p=search(es,costs,ids,total,seed,40000,near)
                candidates.append(p["mapping"])
        placement=min(candidates,key=lambda p:(score(p,es,quality),score(p,es,count),p))
        for b in "xz":
            src=scheduled(code,b,s["layers"]);qc=compile_candidate(src,placement,net);c=convert(qc,src)
            val=audit_counts(src,sim.run(qc,shots=128,seed_simulator=12331).result().get_counts());require(val["raw_syndrome_shots"]==val["raw_observable_flips"]==0,"ideal replay")
            p=save(qc,f"orbit-{n}",b)
            row=dict(name=f"orbit-{n}",code=code,schedule=s,basis=b,resources=resources(qc),ideal=val,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),rows=measure(c,qc))
            results.append(row);print(row["name"],b,row["resources"],row["rows"],flush=True)
            out.write_text(json.dumps(results,indent=2))
    return results
if __name__=="__main__":
    run(json.loads(Path(sys.argv[1]).read_text()),HERE/"evidence/geometry-panel.json")
