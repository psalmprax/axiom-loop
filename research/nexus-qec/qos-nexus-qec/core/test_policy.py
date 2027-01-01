from fractions import Fraction
import pytest
from policy import *
def sample(**changes):
    b=baseline(10000000);d={"scope":SAME,"width":10000000,"physical":b["physical"],"joint_upper":str(b["joint_upper"]/2),"proof_verified":True,"same_contract":True,"label":"fixture","evidence_sha256":"a"*64};d.update(changes);return d
def test_same_model_only():
    assert decision(sample())["decision"]=="promoted_scoped_memory"
    assert decision(sample(scope=IDEAL,same_contract=False,physical=20_000_000))["decision"]=="separate_research"
    assert decision(sample(scope=CIRCUIT,same_contract=False,joint_upper=None))["decision"]=="separate_research"
    with pytest.raises(Refusal):decision(sample(scope=IDEAL,same_contract=True))
def test_no_tradeoff_promotion():
    b=baseline(10000000)
    assert decision(sample(physical=b["physical"]+1))["decision"]=="retained_incumbent"
    assert decision(sample(joint_upper=str(b["joint_upper"])))["decision"]=="retained_incumbent"
    assert decision(sample(proof_verified=False))["decision"]=="refused"
    assert decision(sample(joint_upper="1/100"))["decision"]=="refused"
def test_unit_and_type_safety():
    for obj in [sample(joint_upper=.0001),sample(physical=True),sample(joint_upper="2"),sample(evidence_sha256="bad"),sample(same_contract="yes")]:
        with pytest.raises(Refusal):decision(obj)

def test_fixed_duration_scope_is_distinct():
    assert decision(sample(scope=FIXED,same_contract=False,physical=500_000_000))["decision"]=="fixed_duration_pareto_candidate"
    with pytest.raises(Refusal):decision(sample(scope=FIXED,same_contract=True))
