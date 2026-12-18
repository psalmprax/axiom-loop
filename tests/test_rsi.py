"""Archive parent selection and human sign-off."""
import shutil

import pytest

from axiom_loop import approval as A
from axiom_loop import loop as L
from axiom_loop.core import FilePin, IntegrityError, Ledger


def test_parent_weights_favour_score_and_penalise_children():
    entries = [{"score": 0.2, "children": 0}, {"score": 0.6, "children": 0}, {"score": 0.6, "children": 3}]
    w = L.parent_weights(entries)
    assert w[1] > w[0] and w[1] > w[2]
    assert all(x > 0 for x in w)          # nobody is ever ruled out


def test_two_processes_can_append_to_one_ledger(tmp_path):
    a, b = Ledger(tmp_path / "l.jsonl"), Ledger(tmp_path / "l.jsonl")
    for i in range(4):
        (a if i % 2 else b).append("r", {"i": i})
    Ledger(tmp_path / "l.jsonl").verify()


def test_harness_pin_detects_edits(tmp_path):
    (tmp_path / "gate.py").write_text("ALPHA = 0.05\n")
    pin = FilePin.create("h", tmp_path, ["gate.py"])
    pin.check()
    (tmp_path / "gate.py").write_text("ALPHA = 0.5\n")
    with pytest.raises(IntegrityError):
        pin.check()


@pytest.fixture(scope="module")
def human_run(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setattr(L, "gate", lambda results, alpha=0.05: (True, "forced for the test"))
    r = L.Run(tmp_path_factory.mktemp("rsi"), scale="tiny", steps=30, archive=True, approval="human")
    r.history = r.run(2)
    mp.undo()
    return r


def test_human_mode_never_promotes_by_itself(human_run):
    recs = human_run.ledger.records()
    assert [h["status"] for h in human_run.history] == ["pending", "pending"]
    assert A.incumbent(recs) == "uniform" and not [r for r in recs if r["kind"] == "promote"]
    assert set(A.pending(recs)) == {"cand-1", "cand-2"}
    packet = (human_run.dir / "review" / "cand-1.md").read_text()
    assert "| project | incumbent solved |" in packet and "## nnps" in packet
    card = [r["payload"] for r in recs if r["kind"] == "operator_card"][0]
    assert card["approval"] == "human" and card["archive"] is True


def test_archive_records_parents(human_run):
    sel = [r["payload"] for r in human_run.ledger.records() if r["kind"] == "select"]
    assert sel[0]["parent"] == "uniform" and set(sel[1]["weights"]) == {"uniform", "cand-1"}
    assert human_run.archive["cand-2"]["parent"] in ("uniform", "cand-1")


def test_approval_checks_weights_staleness_and_names(human_run):
    d = human_run.dir
    with pytest.raises(ValueError):
        A.decide(d, "cand-1", by="  ")
    weights = d / "models" / "cand-1" / "model.safetensors"
    shutil.copy(weights, d / "saved")
    weights.write_bytes(weights.read_bytes()[:-1] + b"\x00")
    with pytest.raises(IntegrityError):
        A.decide(d, "cand-1", by="tester")
    shutil.copy(d / "saved", weights)
    assert A.decide(d, "cand-2", by="tester", note="looks right") == "cand-2"
    with pytest.raises(ValueError, match="re-gated"):
        A.decide(d, "cand-1", by="tester")
    assert human_run.incumbent == "cand-2"      # the running loop reads promotions from the ledger
    recs = human_run.ledger.records()
    assert [r["payload"]["by"] for r in recs if r["kind"] == "promote"] == ["tester"]


def test_rejection_does_not_promote(tmp_path):
    led = Ledger(tmp_path / "ledger.jsonl")
    (tmp_path / "models" / "cand-1").mkdir(parents=True)
    (tmp_path / "models" / "cand-1" / "model.safetensors").write_bytes(b"w")
    from axiom_loop.core import file_digest
    led.append("model", {"tag": "cand-1", "sha256": file_digest(tmp_path / "models" / "cand-1" / "model.safetensors")})
    led.append("gate", {"tag": "cand-1", "status": "pending", "gated_against": "uniform", "reason": "r"})
    assert A.decide(tmp_path, "cand-1", by="tester", approve=False) == "uniform"
    assert A.pending(led.records()) == {}
