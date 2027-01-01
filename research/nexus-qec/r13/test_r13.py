import json,lzma
from pathlib import Path
import numpy as np
import pytest
import stim
from receipts import load_joint,sha
from joint_search import HERE,BIN,read_binary,signatures
from calibration import load_profile,device
from live_contract import freeze,replay,canonical
from qiskit_aer import AerSimulator
from apedp_dyn.nexus_hardware_r11 import verify_css_exact
from campaign import scaled

def test_receipts():
    d=load_joint()
    assert len(d["training"])==136 and d["total_placement_moves"]==17272000
    for r in d["final"]:
        assert sha((BIN/r["source"]).read_bytes())==r["source_sha256"]
        raw=(BIN/r["binary"]).read_bytes()
        assert sha(raw)==r["compressed_sha256"] and sha(lzma.decompress(raw))==r["qpy_sha256"]
    c=json.loads((HERE/"evidence/confirm.json").read_text())
    assert c["strict_admission"] and len(c["comparisons"])==8 and all(r["candidate_upper"]<r["baseline_lower"] for r in c["comparisons"])
    a=json.loads((HERE/"evidence/d4.json").read_text())["code"]
    assert verify_css_exact(a["n"],a["sx"],a["sz"],1,a["dx"],a["dz"])
    for p in (HERE/"profiles").glob("*.xz"):
        load_profile(p)

def test_asymmetric_pauli_signature():
    c=stim.Circuit("R 0 1\nPAULI_CHANNEL_2(0.1,0,0,0,0,0,0,0,0,0,0,0,0,0,0) 0 1\nM 0 1\nDETECTOR rec[-2]\nOBSERVABLE_INCLUDE(0) rec[-1]")
    loc,_,n,o=signatures(c)
    assert n==1 and o==1 and len(loc)==1 and loc[0][0][0]==2
    assert abs(float(signatures(scaled(c,1.25))[0][0][0][1])-.125)<1e-12

def test_plan_raw_counts_and_rejection():
    p=HERE.parent/"r9/profiles/sherbrooke-2025-02-26.json"
    with pytest.raises(ValueError):freeze(p,"2027-01-01T04:00:00+01:00",live=True)
    plan=freeze(p,"2027-01-01T04:00:00+01:00",blocks=1,shots=16)
    sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    runs=[]
    for step in plan["schedule"]:
        a=plan["arms"][step["arm"]];counts=sim.run(read_binary(BIN/a["binary"]),shots=16,seed_simulator=123).result().get_counts()
        runs.append(dict(index=step["index"],job_id=f"synthetic-test-{step['index']}",qpy_sha256=a["qpy_sha256"],completed_at="2027-01-01T04:01:00+01:00",counts=dict(counts)))
    result=dict(plan_sha256=sha(canonical(plan)),backend=plan["backend"],calibration_sha256=plan["calibration_sha256"],runs=runs)
    assert not replay(plan,result,True)["provider_attestation"]
    with pytest.raises(ValueError):replay(plan,result)
    runs[1]["job_id"]=runs[0]["job_id"]
    with pytest.raises(ValueError):replay(plan,result,True)
