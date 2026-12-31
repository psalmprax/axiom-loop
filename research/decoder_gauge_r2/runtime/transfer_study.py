"""Actual R1 CCX control admission/native replay and explicit model ABI separation."""
from __future__ import annotations
import ast, hashlib, itertools, json, re, subprocess, sys
from pathlib import Path
from kernel_admission import VERSION, parse, admit, dispatch, concrete, digest

PINS={
"research/langlands_ccx/native/controls.py":"31df7bb5bdaca56352e36d96e8a6bab05623afa2c5b3b2780353347b7fd8590f",
"research/langlands_ccx/native/projected_control.py":"8fc79c937b2b058890dd3689676d6223f25d2c4b42dc4c15abeb6a6c4056a2d7",
}
KIT="c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def verified_pairs(loop):
    head=subprocess.check_output(['git','-C',str(loop),'rev-parse','HEAD'],text=True).strip()
    path=next(iter(PINS))
    p=loop/path
    assert sha(p)==PINS[path] and p.read_bytes()==subprocess.check_output(['git','-C',str(loop),'show',head+':'+path])
    module=ast.parse(p.read_text())
    assignments=[n for n in module.body if isinstance(n,ast.Assign) and [t.id for t in n.targets if isinstance(t,ast.Name)]==['pairs']]
    assert len(assignments)==1
    return ast.literal_eval(assignments[0].value),head

def compact_pair(old,new):
    wires=sorted(set(map(int,re.findall(r'\bq(\d+)\b',old+'\n'+new))))
    def prog(raw):
        gates=[]
        for line in raw.splitlines():
            L=line.split()
            # Preserve unsupported operations rather than silently erase them.
            g=[L[0]]+[wires.index(int(x[1:])) if re.fullmatch(r'q\d+',x) else x for x in L[1:]]
            gates.append(g)
        return {'abi':VERSION,'wires':len(wires),'clean':[],'gates':gates}
    return prog(old),prog(new),wires

def native_check(k,raw,wires,km,np):
    grid=np.array(list(itertools.product([False,True],repeat=len(wires))),dtype=bool).T
    # Retain exact physical wire labels, including large registers.
    rows=[]
    for seed in (738397,965731):
        c=km.Circuit("X q888\nX q888\n"+raw+"\n")
        s=km.Simulator(batch_size=grid.shape[1],seed=seed,counting_operations=True,debug_print=False)
        s.use_same_registers_as(c)
        r=km.array([km.q(q) for q in wires])
        s.write_across_shots(r,grid);s.do(c)
        val=s.read_across_shots(r);phase=s.read_phase_flipped_across_shots()
        for j in range(grid.shape[1]):
            x=sum(int(grid[i,j])<<i for i in range(len(wires)))
            exp,sgn=concrete(k,x)
            got=sum(int(val[i,j])<<i for i in range(len(wires)))
            assert (exp,sgn)==(got,int(phase[j]))
        rows.append({"seed":seed,"shots":grid.shape[1],"native_t_like":int(s.operation_statistics().num_toffoli_like)})
    return rows

def run_study(repos):
    import numpy as np
    loop=Path(repos["loop"]).resolve();out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
    kit=Path(repos["kickmix"]).resolve();assert sha(kit)==KIT
    sys.path.insert(0,str(kit.parent));import kickmix as km
    pairs,head=verified_pairs(loop);rows=[]
    for kind,(old,new) in pairs.items():
        a,b,wires=compact_pair(old,new)
        if kind=="sink":
            # HMR changes register/measurement semantics and is categorically
            # outside the signed-unitary admission ABI. No admission possible.
            rejected=False
            try:parse(a)
            except ValueError:rejected=True
            assert rejected
            rows.append({"kind":kind,"admitted":False,"scope":"HMR measurement/feedback unsupported by ABI"})
            continue
        pa,pb=parse(a),parse(b)
        no_tradeoff=admit(a,b,pa.hash)
        k,r=dispatch(a,b,pa.hash,max_extra_gates=2)
        assert k.used_candidate
        nr=native_check(pa,old,wires,km,np);nc=native_check(pb,new,wires,km,np)
        for q,z in zip(nr,nc):
            assert q["native_t_like"]==pa.cost["t_like"]*q["shots"]
            assert z["native_t_like"]==pb.cost["t_like"]*z["shots"]
            assert z["native_t_like"]<q["native_t_like"]
        # Tamper by adding phase; explicit budget large enough not to mask
        # semantic mismatch as resource rejection.
        m=json.loads(json.dumps(b));m["gates"].append(["Z",0])
        bad=admit(a,m,pa.hash,max_extra_gates=3)
        assert not bad["passed"] and "ANF" in bad["reason"]
        rows.append({"kind":kind,"admitted":True,"strict_default":no_tradeoff["passed"],
                     "physical_wires":wires,"admission":r,"old_native":nr,"new_native":nc,
                     "phase_tamper_refused":True})
    # Actual source-domain incompatibility, checked algebraically, with
    # shape checked independently by the frozen model regression.
    from model_capability import MODEL,GF4096,dispatch_capability
    decision=dispatch_capability(MODEL,GF4096)
    assert not decision["candidate_admitted"]
    result={"passed":True,"scope":"Source-pinned R1 local signed-reversible control ABI; not a production OS, full decoder, HMR verifier or model speedup","sources":[{"path":p,"sha256":h,"revision":head} for p,h in PINS.items()]+[{"file":"kickmix.so","sha256":KIT}],"controls":rows,
            "controls_admitted":sum(r["admitted"] for r in rows),"strict_default_controls":sum(r.get("strict_default",False) for r in rows),
            "native_executions":sum(sum(q["shots"] for q in r.get("old_native",[])+r.get("new_native",[])) for r in rows),
            "model_domain_dispatch":decision,"full_decoder_admitted":False}
    (out/"kernel-admission-study.json").write_text(json.dumps(result,sort_keys=True,indent=2))
    return result

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--loop",required=True);p.add_argument("--kickmix",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    print(json.dumps(run_study({"loop":a.loop,"kickmix":a.kickmix,"study_output":a.out}),indent=2))
