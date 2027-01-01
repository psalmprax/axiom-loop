"""Small public checkout checks; raw circuit/proof replay requires companion archive."""
from pathlib import Path
import copy,json
import pytest
from campaign import ROOT,c
D=ROOT/"qos-nexus"
def load(path):return json.loads(Path(path).read_text())
def test_committed_release_contract():
    p=load(D/"campaign.json")
    r=load(D/"results/integration-receipt.json")
    assert p["problem_id"]==c.content_id(p["problem"])==r["campaign_id"]==r["incumbent"]["problem_id"]
    for entry in [*r["contract_envelopes"].values(),r["geometry_contract"],r["phase_contract"]]:
        c.validate_receipt(entry["receipt"],p["problem"],entry["candidate"])
    ph=r["phase_contract"];c.validate_receipt(ph["challenger_receipt"],p["problem"],ph["challenger"])
    m=r["incumbent"]["arithmetic"]["metrics"]
    assert m["gates"]==50*sum(x["candidate"]["result"]["gates"]for x in r["contract_envelopes"].values())==43802950
    assert m["toffoli_like"]==50*sum(x["candidate"]["result"]["toffoli_like"]for x in r["contract_envelopes"].values())==1146400
    assert len(r["role_evidence"])==7 and r["actual_specialist_workers"]==6
def test_changed_contract_refused():
    p=load(D/"campaign.json");r=load(D/"results/integration-receipt.json")
    bad=copy.deepcopy(r["contract_envelopes"]["primary"]["candidate"]);bad["result"]["gates"]-=1
    with pytest.raises(c.ContractError):c.validate_receipt(r["contract_envelopes"]["primary"]["receipt"],p["problem"],bad)
