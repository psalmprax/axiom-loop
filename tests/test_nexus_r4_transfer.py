"""Dependent transfer receipts must preserve the evidence they are about."""
import copy,json,os
from pathlib import Path
import pytest
from axiom_loop.nexus.transfer_r4 import check_rows
from axiom_loop.nexus.orchestrator import pinned_roots

@pytest.fixture(scope="module")
def observed():
    root=os.environ.get("NEXUS_REPO_ROOT")
    output=os.environ.get("NEXUS_R4_OUTPUT")
    if not root or not output:pytest.skip("requires actual integrated R4 campaign")
    f=Path(output)/"study-artifacts/stem_r4/stem_r4/study.json"
    assert f.is_file()
    return pinned_roots(Path(root)),json.loads(f.read_bytes())

def test_actual_dependent_transfer(observed):
    repos,full=observed
    r=check_rows(repos,full);c=r["counts"]
    assert c["admitted"]==c["truth_equivalent"]==24
    assert c["linked_receipts"]==24 and c["verified_forms"]==96
    assert c["r3_positive_factor_equivalent"]==0 and c["r4_positive_factor_equivalent"]==24
    assert c["new_hole_refused"]==c["wrong_units_refused"]==24
    assert all(x["measurement_admitted"] and x["measurement_receipt_id"]for x in r["rows"])

@pytest.mark.parametrize("mutate",[
    lambda r:r["r4"]["canonical_form"][0][0].__setitem__(1,"999"),
    lambda r:r.__setitem__("dimension","power"),
    lambda r:r["r4"].__setitem__("admitted",False),
])
def test_detached_measurement_claim_refused(observed,mutate):
    repos,full=observed
    bad=copy.deepcopy(full);bad["development"]["rows"]=bad["development"]["rows"][:1]
    bad["independent_holdout"]["rows"]=[]
    mutate(bad["development"]["rows"][0])
    with pytest.raises(ValueError):check_rows(repos,bad)
