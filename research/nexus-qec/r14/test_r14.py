from pathlib import Path
import copy,hashlib,json,sys
import numpy as np
import pytest
from fractions import Fraction
from axiom_loop.research.qwp_memory import DeltaMemory
from apedp_dyn.nexus_qwp_r14 import verify_journal,exact_signed,verify_program
from axiom_gtc.qwp_signed_posterior import IncrementalWalsh,ratio_kernel
from scientia_x.qwp_linear_processor import compile_rows
from full_delta import native,apply
from qpu_replay import freeze_plan,replay_plan,sha
from live_contract import canonical
from joint_search import read_binary
from qiskit_aer import AerSimulator
HERE=Path(__file__).resolve().parent

def test_memory_journal_and_tamper():
    m=DeltaMemory(5,16);r=m.transact(m.head,[(1,123),(4,65535)])
    s=m.snapshot();assert verify_journal(5,16,[r],m.head)==s["values"]
    with pytest.raises(ValueError):m.transact(r["previous"],[(0,3)])
    with pytest.raises(ValueError):m.transact(m.head,[(1,9),(1,10)])
    assert s==m.snapshot()
    bad=copy.deepcopy(r);bad["changes"][0][2]=124
    with pytest.raises(ValueError):verify_journal(5,16,[bad],m.head)

def test_rational_small_redteam_and_native():
    rng=np.random.default_rng(451)
    import os
    lib=os.environ.get("QWP_NATIVE")
    fn=native(lib) if lib else None
    for _ in range(16):
        loc=[[(int(m),Fraction(int(p),128)) for m,p in zip(rng.integers(0,16,3),rng.integers(1,10,3))] for j in range(8)]
        w=IncrementalWalsh(3,loc);d=w.transform(1);truth=exact_signed(loc,3)
        assert np.allclose(d,[float(v) for v in truth],atol=1e-12)
        new=[(m,p*Fraction(5,4)) for m,p in loc[2]];m,k=ratio_kernel(loc[2],new,3)
        a=apply(fn,d,m,k) if fn else sum(v*d[np.arange(len(d))^int(mask)] for mask,v in zip(m,k))
        w.patch([(loc[2],new,1)]);assert np.allclose(a,w.transform(1))
    p=compile_rows(5,[3,7,9,15,31]);assert verify_program([3,7,9,15,31],p)
    p["outputs"][0]=-1
    with pytest.raises(ValueError):verify_program([3,7,9,15,31],p)

def test_receipt_integrity():
    root=HERE/"evidence"
    for name in ("adaptive","portfolio"):
        d=json.loads((root/(name+".json")).read_text())
        for panel in d["panels"]:
            for item in panel["episodes"]:
                assert hashlib.sha256((root/item["file"]).read_bytes()).hexdigest()==item["sha256"]
    d=json.loads((root/"full-delta.json").read_text())
    assert all(r["nontrivial_decision_disagreements"]==0 and r["max_mass_error"]<1e-10 for r in d)

def test_live_replay_dry_and_rejections():
    p=HERE.parent/"r9/profiles/sherbrooke-2025-02-26.json"
    with pytest.raises(ValueError):freeze_plan(p,"2027-01-01T04:30:00+01:00",live=True)
    plan=freeze_plan(p,"2027-01-01T04:30:00+01:00",epochs=1,pilots=16,shots=16)
    sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    runs=[]
    for step in plan["schedule"]:
        a=plan["arms"][step["arm"]];qc=read_binary(HERE.parent/"r13/binaries"/a["binary"])
        counts=dict(sim.run(qc,shots=16,seed_simulator=123).result().get_counts())
        runs.append(dict(index=step["index"],completed_at="2027-01-01T04:31:00+01:00",job_id="synthetic-"+str(step["index"]),qpy_sha256=a["qpy_sha256"],counts=counts))
    result=dict(plan_sha256=sha(canonical(plan)),backend=plan["backend"],calibration_sha256=plan["calibration_sha256"],runs=runs)
    assert not replay_plan(plan,result,True)["provider_attestation"]
    with pytest.raises(ValueError):replay_plan(plan,result)
    runs[1]["job_id"]=runs[0]["job_id"]
    with pytest.raises(ValueError):replay_plan(plan,result,True)

def test_guarded_controller_checkpoint_and_frozen_actions(tmp_path):
    from axiom_loop.research.qwp_controller import GuardedController,guard
    from verify_qwp_receipts import episodes,check
    root=HERE/"evidence"
    d=json.loads((root/"robust-confirm.json").read_text())
    for panel in d["panels"]:
        for ep in episodes(panel):
            for r in ep["epochs"]:
                assert guard(r["unguarded"],r["posterior"],r["gains"],r["deviance"],d["deviance_thresholds"])==r["guarded"]
    assert check()["robust-confirm"]["strict_admission"]
    like=[np.array([[.9,.1],[.1,.9]])]*4;risk=np.array([[[.1,.6],[.1,.6]],[[.3,.1],[.3,.1]]]);threshold=[1e6,1e6]
    c=GuardedController(like,risk,threshold)
    p=[np.ones(8,dtype=int)]*4;action=c.propose(p)
    assert action["layout"]==1
    f=tmp_path/"checkpoint.json";head=c.checkpoint(f);r=GuardedController.resume(like,risk,threshold,f,head)
    assert verify_journal(c.memory.snapshot()["registers"],256,c.records,head)==c.memory.snapshot()["values"]
    assert c.propose(p)==r.propose(p)
    with pytest.raises(ValueError):GuardedController.resume(like,risk,threshold,f,"wrong")
