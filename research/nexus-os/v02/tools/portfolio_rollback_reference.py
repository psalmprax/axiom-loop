"""Inject faults only after real source-pinned scientific router calls."""
import argparse,copy,json,tempfile
from pathlib import Path
from axiom_loop.nexusq import scientific_dispatch as router
from axiom_loop.nexusq import scientific_portfolio as m

p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
rows=[[x,7*x*x+3] for x in range(31,79)]
params={"degree":2,"max_scope":2,"observations":rows[:21],"adjudication":rows[21:30],"forward":rows[30:39],"replication":rows[39:]}
req={"schema":m.REQUEST,"operations":[{"id":"equations","request":router.descriptor("discovery.implicit_polynomial",params)}]}
actual=router.dispatch;results={}
def run(root,rounds=4):
    return m.run(req,root,max_jobs=1,rounds=rounds)
def fault(kind):
    def invoke(*args,**kwargs):
        real=actual(*args,**kwargs);assert real["verified"]
        child=Path(kwargs["checkpoint"]);child.write_bytes(b'{"fault":"post-dispatch mutation"}')
        if kind=="refusal":
            return {**real,"verified":False}
        if kind=="exception":raise ValueError("injected post-dispatch failure")
        if kind=="exact_mutant":
            r=copy.deepcopy(real);r["exact_result"][0]["admitted"]=not r["exact_result"][0]["admitted"]
            r["proof"]["exact_result_sha256"]=router.digest(r["exact_result"])
            r["result_sha256"]=router.digest({k:v for k,v in r.items() if k!="result_sha256"})
            return r
        return real
    return invoke
for kind in ("refusal","exception","exact_mutant","tie"):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);child=root/"equations.child.json";assert run(root)["verified"]
        if kind=="tie":assert run(root)["metrics"]["promoted_reuse"]==1
        prior=child.read_bytes();state=m.read_state(root/"portfolio.json");old=state["entries"]["equations"]["incumbent"]
        router.dispatch=fault(kind)
        try:r=run(root)
        finally:router.dispatch=actual
        assert child.read_bytes()==prior and r["attempts"][0]["child_rollback"]
        assert bool(r["verified"])==(kind=="tie")
        s=m.read_state(root/"portfolio.json");assert s["entries"]["equations"]["incumbent"]==old
        assert run(root)["verified"] # rollback must not stall normal continuation
        results[kind]={"restored_exact_bytes":True,"incumbent_preserved":True,"continued":True,"decision":r["attempts"][0]["decision"]}
with tempfile.TemporaryDirectory() as td:
    root=Path(td);child=root/"equations.child.json";assert run(root)["verified"]
    child.write_bytes(b'user-tampered-preflight');count=[0]
    def must_not_call(*a,**k):count[0]+=1;raise AssertionError("preflight executed")
    router.dispatch=must_not_call
    try:r=run(root)
    finally:router.dispatch=actual
    assert not r["verified"] and count[0]==0 and child.read_bytes()==b'user-tampered-preflight' and not r["attempts"][0]["child_rollback"]
    results["preflight_tamper"]={"unchanged":True,"dispatch_calls":0,"rollback":False}
    old=m.read_state(root/"portfolio.json")
    for kind in ("child_hash","history"):
        mutant=copy.deepcopy(old)
        if kind=="child_hash":mutant["entries"]["equations"]["child_sha256"]=True
        else:mutant["entries"]["equations"]["history"][0]["round"]=True
        mutant["seal"]=router.digest({k:v for k,v in mutant.items() if k!="seal"})
        router.atomic_json(root/"portfolio.json",mutant)
        try:run(root);raise AssertionError("re-sealed invalid checkpoint accepted")
        except ValueError:pass
        results["resealed_"+kind]={"refused":True}
a.output.write_text(json.dumps({"schema":"nexus.portfolio.rollback-test.v1","controls":results},indent=2)+"\n")
print(a.output.read_text())
