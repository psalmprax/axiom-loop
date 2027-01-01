"""Actual GTC benchmark circuit families plus frozen independent structured holdout."""
from pathlib import Path
import argparse,hashlib,importlib.util,itertools,json,random,subprocess,sys,time
from contextlib import contextmanager
PIN="eed94a2069f0011530ac3030bf68c30ec777ab29"
PINS={"benchmarks/virtual_quantum_benchmark.py":"1eda96dbd9311b06aabfd40f57803f4981033aa703f809ab782972bd80bfcae9",
      "src/axiom_gtc/exact_frame_simulator.py":"601ca605bd3e220adea196eb5864751a9ddfd06a3251f747b0981784c337cb6a"}
SEED=2873301

def source(gtc):
    assert subprocess.check_output(["git","-C",str(gtc),"rev-parse","HEAD"],text=True).strip()==PIN
    for p,h in PINS.items():
        raw=(gtc/p).read_bytes();assert hashlib.sha256(raw).hexdigest()==h and raw==subprocess.check_output(["git","-C",str(gtc),"show",PIN+":"+p])
    sys.path.insert(0,str(gtc/"src"))
    spec=importlib.util.spec_from_file_location("gtc_bench_pinned",gtc/"benchmarks/virtual_quantum_benchmark.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def panel(gtc):
    m=source(gtc)
    # Capture the actual frozen source random circuit generator, not its results.
    circuits=[]
    m.compare=lambda n,c,**kwargs: circuits.append((n,c))or {}
    m.random_panel()
    rng=random.Random(SEED);cases=[]
    def add(name,n,gates,queries):
        cases.append({"name":name,"n":n,"gates":[list(g)for g in gates],"queries":[[int(x),int(z)]for x,z in queries]})
    for i,(n,gs)in enumerate(circuits):
        if n!=12:continue
        add("gtc_random12_"+str(i)+"_local",n,gs,[(0,1<<rng.randrange(n)),(1<<rng.randrange(n),0)])
        add("gtc_random12_"+str(i)+"_broad",n,gs,[(rng.randrange(1<<n),rng.randrange(1<<n))for _ in range(8)])
    # GTC documented large families: use both widths and both low/broad requests.
    for n in (12,64):
        ghz=[("H",0)]+[("CX",i,i+1)for i in range(n-1)]+[("T",0)]
        add(f"gtc_ghz_{n}_Z",n,ghz,[(0,1),(0,(1<<0)|(1<<(n-1)))])
        add(f"gtc_ghz_{n}_phase",n,ghz,[((1<<n)-1,0),((1<<n)-1,1)])
        magic=[g for q in range(n)for g in (("H",q),("T",q))]
        add(f"gtc_product_{n}_local",n,magic,[(1,0),(0,1),(2,2)])
        add(f"gtc_product_{n}_all_axes",n,magic,[(1<<q,0)for q in range(n)]+[(1<<q,1<<q)for q in range(n)]+[(0,1<<q)for q in range(n)])
        # Fresh sectors with random disjoint 4-wire blocks. Every wire involved;
        # selecting a few local observables has a provably smaller causal cone.
        for rep in range(4):
            w=list(range(n));rng.shuffle(w)
            g=[]
            for j in range(0,n,4):
                a,b,c,d=w[j:j+4]
                g.extend([("H",a),("H",b),("T",a),("CX",a,b),("CCZ",a,b,c),("H",c),("CCX",a,c,d),("T",d),("CZ",a,d)])
            add(f"fresh_sector_{n}_{rep}_local",n,g,[(0,1<<w[0]),(1<<w[1],0),(1<<w[3],1<<w[3])])
            add(f"fresh_sector_{n}_{rep}_wide",n,g,[(rng.randrange(1<<n),rng.randrange(1<<n))for _ in range(3)])
    return cases

def encode(cases):return json.dumps(cases,sort_keys=True,separators=(",",":")).encode()
@contextmanager
def exact_arithmetic_counter():
    # Count the same coefficient helper functions in both actual backends,
    # including work used to construct observables and output expectations.
    import axiom_gtc.exact_frame_simulator as mod
    keys=("_add","_mul","_scale","_neg","_iphase")
    old={k:getattr(mod,k)for k in keys};count={k:0 for k in keys}
    def wrap(k,f):
        def call(*args,**kwargs):count[k]+=1;return f(*args,**kwargs)
        return call
    try:
        for k,f in old.items():setattr(mod,k,wrap(k,f))
        yield count
    finally:
        for k,f in old.items():setattr(mod,k,f)

def run_study(repos):
    import numpy as np
    gtc=Path(repos["gtc"]).resolve();out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
    cases=panel(gtc);raw=encode(cases)
    assert raw==(out/"frozen-virtual-panel.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==(out/"frozen-virtual-panel.sha256").read_text().strip()
    from axiom_gtc.exact_frame_simulator import ExactFrameSimulator,FactoredFrameSimulator
    from heisenberg import evaluate_batch,evaluate_one,preflight,NONLINEAR
    def factory(n):return FactoredFrameSimulator(n,max_support=65536,max_total_support=65536)
    rows=[]
    for i,c in enumerate(cases):
        n=c["n"];gs=c["gates"];qs=c["queries"]
        # Baseline charges one complete forward simulation for every batch,
        # not one per Pauli observable; avoids unfair per-query rebuilding.
        if i%2:
            t=time.perf_counter_ns();b,r=evaluate_batch(n,gs,qs,factory);bt=time.perf_counter_ns()-t
            t=time.perf_counter_ns();s=factory(n).run(gs);a=[s.pauli_expectation(x,z)for x,z in qs];at=time.perf_counter_ns()-t
        else:
            t=time.perf_counter_ns();s=factory(n).run(gs);a=[s.pauli_expectation(x,z)for x,z in qs];at=time.perf_counter_ns()-t
            t=time.perf_counter_ns();b,r=evaluate_batch(n,gs,qs,factory);bt=time.perf_counter_ns()-t
        assert a==b
        base_nl=s.metrics()["nonclifford_updates"];assert base_nl==r["forward_nonlinear_updates"]
        # Separate instrumented replays; never include profiling overhead in
        # the uninstrumented timing comparison.
        with exact_arithmetic_counter() as ac:
            ref=factory(n).run(gs);ar=[ref.pauli_expectation(x,z)for x,z in qs]
        with exact_arithmetic_counter() as bc:
            br,rr=evaluate_batch(n,gs,qs,factory)
        assert ar==br==a and rr==r
        if n==12:
            dense=ExactFrameSimulator(n,max_support=1<<n).run(gs)
            assert a==[dense.pauli_expectation(x,z)for x,z in qs]
        else:
            dense=None
        charged=base_nl if r["route"]!="heisenberg" else r["actual_nonlinear_expansions"]
        charged+=r["discarded_nonlinear_work"]
        rows.append({"name":c["name"],"width":n,"queries":len(qs),"source":"frozen GTC source" if c["name"].startswith("gtc") else "fresh seeded structured holdout",
                     "route":r,"reference_updates":base_nl,"charged_candidate_nonlinear_units":charged,
                     "reference_ns":at,"candidate_ns":bt,"secondary_exact_forward":dense is not None,
                     "reference_exact_coefficient_calls":ac,"candidate_exact_coefficient_calls":bc})
    # Independent random dense Pauli check using direct statevector gates.
    from independent_oracle import random_check
    random_receipt=random_check()
    result={"passed":True,"scope":"Pauli observable query batches on structured Clifford+T circuits from |0>; exact reverse operator or incumbent forward; no whole-state replacement or physical speedup",
            "source_commit":PIN,"sources":PINS,"frozen_panel_sha256":hashlib.sha256(raw).hexdigest(),
            "batches":len(rows),"queries":sum(r["queries"]for r in rows),"heisenberg_batches":sum(r["route"]["route"]=="heisenberg"for r in rows),
            "baseline_forward_nonlinear_updates":sum(r["reference_updates"]for r in rows),
            "candidate_charged_nonlinear_units":sum(r["charged_candidate_nonlinear_units"]for r in rows),
            "baseline_ns":sum(r["reference_ns"]for r in rows),"candidate_ns":sum(r["candidate_ns"]for r in rows),
            "baseline_coefficient_helper_calls":{k:sum(r["reference_exact_coefficient_calls"][k]for r in rows)for k in rows[0]["reference_exact_coefficient_calls"]},
            "candidate_coefficient_helper_calls":{k:sum(r["candidate_exact_coefficient_calls"][k]for r in rows)for k in rows[0]["candidate_exact_coefficient_calls"]},
            "zero_nonlinear_expansion_batches":sum(r["route"]["route"]=="heisenberg" and r["route"]["actual_nonlinear_expansions"]==0 for r in rows),
            "reference_equal":True,"independent_dense_random":random_receipt,"rows":rows}
    (out/"virtual-heisenberg-study.json").write_text(json.dumps(result,sort_keys=True,indent=2));return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--gtc",required=True);p.add_argument("--out",required=True);p.add_argument("--freeze-only",action="store_true");a=p.parse_args()
    o=Path(a.out).resolve();o.mkdir(parents=True,exist_ok=True)
    if a.freeze_only:
        raw=encode(panel(Path(a.gtc).resolve()));h=hashlib.sha256(raw).hexdigest();(o/"frozen-virtual-panel.json").write_bytes(raw);(o/"frozen-virtual-panel.sha256").write_text(h+"\n");print(h)
    else:
        z=run_study({"gtc":a.gtc,"study_output":a.out});print(json.dumps({k:v for k,v in z.items()if k!="rows"},indent=2))
