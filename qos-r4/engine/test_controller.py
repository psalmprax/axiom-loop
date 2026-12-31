import json
from pathlib import Path
import tempfile
import pytest
import controller as c
from checkpoint_optimizer import Pass,run as r3_run
from semantic_proof import digest

def nochange(x):return x
def wrong(x):return {**x,"gates":[]}
def reduce(x):return {**x,"gates":[["X",0]]}
def different(x):return x
def source():
    return {"version":"qos.circuit.v1","qubits":4,"gates":[["X",0],["CX",1,2],["CX",1,2]],"measure":[0,3]}

def seed(tmp):
    old=[Pass("old", "1",nochange)]
    s=source();db=tmp/"r3.db";r=r3_run(s,db,registry=old)
    p=tmp/"r4";a=c.adopt_r3(p,db,r["receipt"],prior_registry=old)
    return p,a["anchor"],old

def test_adopt_resume_new_pareto(tmp_path):
    p,h,old=seed(tmp_path);reg=old+[Pass("bad","1",wrong),Pass("cancel","1",reduce)]
    def selector(best,eligible,history):return list(reversed(eligible))
    r=c.run(p,reg,selector=selector,max_passes=1,trusted_anchor=h)
    assert r["new_accepts"]==1 and r["best_metric"]["gates"]==1
    s=c.run(p,reg,max_passes=16,trusted_anchor=r["anchor"])
    assert s["best_metric"]["gates"]==1 and s["state"]=="budget" # bad new attempt fails proof
    t=c.run(p,reg,max_passes=16,trusted_anchor=s["anchor"])
    assert t["new_attempts"]==0 and t["best_sha256"]==s["best_sha256"]
    assert s["parent_attempts"]==1
def test_tamper_and_unanchored_audit(tmp_path):
    p,h,old=seed(tmp_path)
    with pytest.raises(c.Refusal):c.run(p,old,max_passes=1)
    assert c.run(p,old,max_passes=0)["state"]=="audit_only"
    s=c.read_json(p/"state.json");s["base_metric"]["gates"]=1;c.atomic(p/"state.json",c.canonical(s))
    with pytest.raises(c.Refusal):c.run(p,old,trusted_anchor=h)
    assert c.recover_anchor(p,h)["anchor"]==h
    assert c.run(p,old,trusted_anchor=h)["new_attempts"]==0
def test_selector_cannot_drop(tmp_path):
    p,h,old=seed(tmp_path)
    with pytest.raises(c.Refusal):c.run(p,old+[Pass("new","1",different)],selector=lambda *a:[],trusted_anchor=h)
def test_wrong_candidate_preserved(tmp_path):
    p,h,old=seed(tmp_path)
    r=c.run(p,old+[Pass("bad","1",wrong)],trusted_anchor=h)
    assert r["state"]=="budget" and r["new_accepts"]==0 and r["best_metric"]["gates"]==3

def test_warm_reopen_does_not_parse_and_detects_bytes(tmp_path,monkeypatch):
    p,h,old=seed(tmp_path)
    s=c.read_json(p/"state.json")
    def no_parse(*a,**k):raise AssertionError("warm no-work resume must not parse")
    monkeypatch.setattr(c,"get_circuit",no_parse)
    r=c.run(p,old,trusted_anchor=h)
    assert r["artifact_parse_skipped"] and r["new_attempts"]==0
    f=p/(s["best_sha256"]+".json.gz");raw=f.read_bytes();f.write_bytes(raw+b"tamper")
    with pytest.raises(c.Refusal):c.run(p,old,trusted_anchor=h)

def test_selector_can_only_order_registered_implementation(tmp_path):
    p,h,old=seed(tmp_path);good=Pass("good","1",reduce)
    def substitute(best,eligible,history):
        return [(Pass("bad","1",wrong),eligible[0][1])]
    r=c.run(p,old+[good],selector=substitute,max_passes=1,trusted_anchor=h)
    assert r["new_accepts"]==1 and r["best_metric"]["gates"]==1

def test_cached_certificate_tamper_refused(tmp_path):
    p,h,old=seed(tmp_path);s=c.read_json(p/"state.json")
    f=p/"proofs"/(s["certificate_sha256"]+".json.gz");raw=f.read_bytes();f.write_bytes(raw+b"tamper")
    with pytest.raises(c.Refusal):c.run(p,old,trusted_anchor=h)
