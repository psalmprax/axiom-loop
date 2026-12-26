import copy
import pytest
from axiom_loop.research.omega_whole_admission import admission,normalize_receipt
from axiom_loop.research.cross_verified_workflow import Domain,run_review
from axiom_loop.core import Ledger,IntegrityError

def receipt(h,seed,score):
    return {"identity":{"circuit_sha256":h*64,"salt":str(seed),"seed":seed,"verifier_sha256":"c"*64,"kickmix_sha256":"d"*64,"batch_size":2048,"num_shots":102400},"verified_shots":102400,"num_qubits":889,"status":"PASS_OFFICIAL_SCORE_COMPONENTS","value_errors":0,"phase_errors":0,"effective_error_rate":.001,"score":score}

def case():
    return {"all_sections_verified":True,"all_registers_preserved":True,"entry_audit":"PASS exact","width":889,"candidate_hash":"a"*64,"source_hash":"b"*64},[receipt("a",1,10),receipt("a",2,10)],[receipt("b",1,20),receipt("b",2,20)]

def test_valid_matched():
    assert admission(*case())["promote_as_local_candidate"]

@pytest.mark.parametrize("bad",[float("nan"),float("inf"),-1,True,0,None])
def test_bad_score(bad):
    a,c,b=case();c[0]["score"]=bad
    assert not admission(a,c,b)["promote_as_local_candidate"]

def test_failed_baseline_width_and_duplicate_baseline():
    a,c,b=case();b[0]["status"]="FAIL_OFFICIAL_ERROR_BOUND"
    assert not admission(a,c,b)["promote_as_local_candidate"]
    a,c,b=case();a["width"]=900
    assert not admission(a,c,b)["promote_as_local_candidate"]
    a,c,b=case();b.append(copy.deepcopy(b[0]))
    assert not admission(a,c,b)["promote_as_local_candidate"]

def test_r9_core_receipt_and_malformed():
    a,c,b=case()
    r={"candidate_sha256":"a"*64,"verifier_sha256":"c"*64,"kickmix_sha256":"d"*64,"salt":"","shots":102400,"batch":2048,"log2_delta":-128,"qubits":889,"verified_shots":102400,"value_errors":0,"phase_errors":0,"effective_error_rate":.001,"score":10,"status":"PASS_OFFICIAL_CORE","official_cli_completed":False}
    assert normalize_receipt(r)["scope"]=="simulator_core"
    assert not admission(a,[r],b)["promote_as_local_candidate"]
    assert not admission(a,[{}],b)["promote_as_local_candidate"]

def test_holdout_history_immutable(tmp_path):
    d=Domain("x",("base",),"base",lambda r,t:{"value":sum(t)},lambda a,b:{"eligible":False,"rank":[1]},str)
    dev={"x":[1,2]}
    def factory(n,i,seen):
        assert isinstance(seen,frozenset)
        with pytest.raises(AttributeError):seen.clear()
        return [1,3]
    with pytest.raises(IntegrityError):run_review([d],dev,factory,Ledger(tmp_path/"ledger"),lambda:None,rounds=1)
    assert dev=={"x":[1,2]}

def test_wrong_verifier_budget_or_unknown_schema():
    for key,value in (("verifier_sha256","e"*64),("num_shots",4096),("batch_size",1024)):
        a,c,b=case();b[0]["identity"][key]=value
        assert not admission(a,c,b)["promote_as_local_candidate"]
    a,c,b=case();c[0]["schema"]="unknown"
    assert not admission(a,c,b)["promote_as_local_candidate"]

def test_actual_historical_receipts_are_readable_but_not_full_budget():
    import json
    from pathlib import Path
    files=list((Path(__file__).resolve().parents[1]/"docs/evidence").glob("omega-r6*score*.json"))
    assert files
    for p in files:
        r=normalize_receipt(json.loads(p.read_text()))
        assert r["scope"]=="score_components" and r["verified"]==4096
