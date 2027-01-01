"""Fresh preregistered Z-only confirmation and integer lower-success certificate."""
from physical_search import *
from projected_bound import choose
from fractions import Fraction
from axiom_gtc.hardware_mass_bound import projected_locations,quantize,dense_lower,dense_claim
from apedp_dyn.nexus_hardware_r11 import verify_dense_mass
from scipy.stats import beta
def run():
    output=[]
    for name in ("r11","p2-count"):
        b="z";qc=read_binary(BIN/f"{name}-{b}.qpy" if (BIN/f"{name}-{b}.qpy").exists() else BIN/f"{name}-{b}.qpy.xz");c=convert(qc,native(b,3))
        locs,_,n,o=signatures(c);mat,dec,dist=posterior(locs,n,o);del mat
        chosen=choose(c,12);decision=None;rows=[]
        for j,label in enumerate(LABELS):
            cc=model(c,qc,label)
            ll,_,nn,oo=signatures(cc);assert n==nn and o==oo==1
            q=quantize(projected_locations(ll,n,chosen),1<<31);mass=dense_lower(q,len(chosen)+1,1<<31);m=1<<len(chosen)
            if decision is None:decision=(mass[m:]>mass[:m]).astype(np.uint8)
            claim=dense_claim(mass,decision,1<<31)
            verify_dense_mass(ll,n,chosen,q,decision,1<<31,claim)
            shots=65536;seed=202701127113+j*271
            ds,y=cc.compile_detector_sampler(seed=seed).sample(shots,separate_observables=True)
            f=int(np.sum(dec[np.asarray(masks(ds),dtype=np.int64)]!=y[:,0]))
            rows.append(dict(profile=label,shots=shots,seed=seed,failures=f,claim=claim,failure_upper=float(Fraction(claim["failure_upper"]))))
        output.append(dict(name=name,resources=resources(qc),chosen=chosen,decision_sha256=hashlib.sha256(decision.tobytes()).hexdigest(),rows=rows))
        print(name,rows,flush=True)
    rows=[]
    for a,b in zip(output[0]["rows"],output[1]["rows"]):
        assert a["profile"]==b["profile"]
        # Simultaneous one-sided intervals for eight bounds; familywise 95%.
        n=a["shots"];x=a["failures"];y=b["failures"];alpha=.05/8
        lo=float(beta.ppf(alpha,x,n-x+1)) if x else 0.
        hi=float(beta.ppf(1-alpha,y+1,n-y)) if y<n else 1.
        rows.append(dict(profile=a["profile"],baseline_lower=lo,candidate_upper=hi,separated=hi<lo,projected_bound_improves=b["failure_upper"]<a["failure_upper"]))
    return dict(scope="Z-terminal-memory only; not a new joint logical architecture or live QPU result",results=output,comparisons=rows,admission=all(r["separated"] and r["projected_bound_improves"] for r in rows),confidence=.95)
if __name__=="__main__":
    (HERE/"evidence/confirm.json").write_text(json.dumps(run(),indent=2))
