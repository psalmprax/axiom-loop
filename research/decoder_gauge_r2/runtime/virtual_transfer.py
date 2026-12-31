"""Actual GTC exact-frame execution of admitted R1 local kernels at 12 and 64 wires."""
from pathlib import Path
import argparse, itertools, json, random, sys, subprocess
from transfer_study import compact_pair,verified_pairs,sha
from kernel_admission import dispatch

GTC_PIN="eed94a2069f0011530ac3030bf68c30ec777ab29"
SIM_SHA="601ca605bd3e220adea196eb5864751a9ddfd06a3251f747b0981784c337cb6a"

def dense(n,gates,np):
    a=np.zeros(1<<n,complex);a[0]=1
    H=np.array([[1.,1.],[1.,-1.]])/np.sqrt(2)
    for op,*q in gates:
        out=np.zeros_like(a)
        for i,v in enumerate(a):
            if op=="H":
                for t in (0,1):out[(i&~(1<<q[0]))|(t<<q[0])]+=H[t,i>>q[0]&1]*v
            elif op=="T":out[i]+=v*np.exp(1j*np.pi/4) if i>>q[0]&1 else v
            elif op in ("X","CX","CCX"):
                out[i^(1<<q[-1]) if all(i>>j&1 for j in q[:-1]) else i]+=v
            elif op in ("Z","CZ","CCZ"):out[i]+=(-v if all(i>>j&1 for j in q) else v)
            elif op=="SWAP":out[i^((1<<q[0])|(1<<q[1])) if (i>>q[0]^i>>q[1])&1 else i]+=v
            else:raise ValueError(op)
        a=out
    return a

def expect(a,x,z):
    p=(x&z).bit_count()&3
    return sum(a[i^x].conjugate()*(1j)**((p+2*((z&i).bit_count()&1))&3)*v for i,v in enumerate(a))

def run_study(repos):
    import numpy as np
    loop=Path(repos["loop"]).resolve();gtc=Path(repos["gtc"]).resolve();out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
    simpath=gtc/"src/axiom_gtc/exact_frame_simulator.py"
    assert sha(simpath)==SIM_SHA and subprocess.check_output(["git","-C",str(gtc),"rev-parse","HEAD"],text=True).strip()==GTC_PIN
    assert simpath.read_bytes()==subprocess.check_output(["git","-C",str(gtc),"show",GTC_PIN+":src/axiom_gtc/exact_frame_simulator.py"])
    sys.path.insert(0,str(gtc/"src"))
    from axiom_gtc.exact_frame_simulator import ExactFrameSimulator,FactoredFrameSimulator,CONE
    pairs,head=verified_pairs(loop);rows=[]
    rng=random.Random(812776)
    for kind,(old,new) in pairs.items():
        if kind=="sink":continue
        a,b,_=compact_pair(old,new)
        from kernel_admission import parse
        admitted,r=dispatch(a,b,parse(a).hash,max_extra_gates=2)
        assert admitted.used_candidate
        k=a["wires"];d=k+1
        for n in (12,64):
            # Arbitrary scattered physical wires; spectator entangled with the
            # first local register. All other wires in |+>, not zero padding.
            mapped=rng.sample(range(n),d)
            spectators=[q for q in range(n)if q not in mapped]
            def chart(g):return (g[0],*(mapped[q] for q in g[1:]))
            def mask(x):return sum(1<<mapped[i] for i in range(d) if x>>i&1)
            for prep_id in (0,1):
                prep=[("H",q)for q in range(d)]
                if prep_id:prep += [("T",q)for q in range(0,d,2)]
                prep += [("CX",0,k)]
                local1=prep+[tuple(g)for g in a["gates"]];local2=prep+[tuple(g)for g in b["gates"]]
                u=dense(d,local1,np);v=dense(d,local2,np)
                assert np.array_equal(u,v) # signed gate application is only exact permutation/sign
                queries=[(0,0),(1,0),(0,1),(1,1)]+[(rng.randrange(1<<d),rng.randrange(1<<d))for _ in range(48)]
                for cls in (ExactFrameSimulator,FactoredFrameSimulator):
                    args={"max_support":1<<d}
                    if cls is FactoredFrameSimulator:args["max_total_support"]=256
                    prep_s=[("H",q)for q in spectators]
                    s=cls(n,**args).run(prep_s+[chart(g)for g in local1])
                    t=cls(n,**args).run(prep_s+[chart(g)for g in local2])
                    assert s.norm_squared()==t.norm_squared()==CONE
                    maximum=0.
                    for x,z in queries:
                        q=s.pauli_expectation(mask(x),mask(z));w=t.pauli_expectation(mask(x),mask(z))
                        assert q==w
                        maximum=max(maximum,abs(complex(q)-expect(u,x,z)))
                    assert maximum<1e-12
                    # Check all nonlocal spectator X marginal expectations;
                    # global all-spectator X parity also preserves coherence.
                    for q in spectators:assert s.pauli_expectation(1<<q,0)==t.pauli_expectation(1<<q,0)==CONE
                    sx=sum(1<<q for q in spectators)
                    assert s.pauli_expectation(sx,0)==t.pauli_expectation(sx,0)==CONE
                    before=s.metrics();after=t.metrics()
                    rows.append({"kind":kind,"width":n,"prep":prep_id,"backend":cls.__name__,
                                 "exact_pauli_checks":len(queries)+len(spectators)+1,"max_dense_error":format(maximum,'.17g'),
                                 "reference_nonclifford_updates":before.get("nonclifford_updates"),"candidate_nonclifford_updates":after.get("nonclifford_updates"),
                                 "reference_metrics":before,"candidate_metrics":after})
    for r in rows:assert r["reference_nonclifford_updates"]>r["candidate_nonclifford_updates"]
    result={"passed":True,"scope":"Actual 12/64-wire exact signed-local coherent simulator transfer; structured product spectators and local spectator entanglement only; no protected QEC/full decoder claim","source_commit":GTC_PIN,"source_sha256":SIM_SHA,"cases":len(rows),
            "exact_pauli_checks":sum(r["exact_pauli_checks"]for r in rows),"reference_nonclifford_updates":sum(r["reference_nonclifford_updates"]for r in rows),
            "candidate_nonclifford_updates":sum(r["candidate_nonclifford_updates"]for r in rows),
            "rows":rows,"complete_decoder_admitted":False}
    (out/"virtual-transfer-study.json").write_text(json.dumps(result,sort_keys=True,indent=2))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--loop",required=True);p.add_argument("--gtc",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    res=run_study({"loop":a.loop,"gtc":a.gtc,"study_output":a.out})
    print(json.dumps({k:v for k,v in res.items()if k!="rows"},indent=2))
