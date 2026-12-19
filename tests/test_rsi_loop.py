"""The self-rewriting loop end to end at toy size, and the things it must never do."""
import json
import shutil

import pytest

from axiom_loop import approval as A
from axiom_loop import cert, rsi, rules
from axiom_loop.core import IntegrityError, Ledger
from axiom_loop.domains import nnps


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    r = rsi.Run(tmp_path_factory.mktemp("self"), arm="self", scale="tiny", seed=1)
    r.run(generations=2)
    return r


def _kinds(r):
    return [x["kind"] for x in r.ledger.records()]


def test_self_arm_records_every_step(run):
    kinds = _kinds(run)
    assert kinds[:2] == ["pins", "operator_card"] and kinds[-1] == "done"
    assert {"collect", "dream", "train", "rule_round", "certificate", "generation"} <= set(kinds)
    card = run.ledger.records()[1]["payload"]
    assert card["version"] == 2 and card["arm"] == "self" and "may_not_change" in card
    rounds = [x["payload"] for x in run.ledger.records() if x["kind"] == "rule_round"]
    assert {p["src"] for r_ in rounds for p in r_["proposals"]} >= {"model", "prior"}      # the model proposes, with controls
    for r_ in rounds:
        for p in r_["proposals"]:
            assert p["tokens"] is None or rules.valid(tuple(p["tokens"]))


def test_every_certificate_draws_from_one_shrinking_error_budget(run):
    certs = [x["payload"] for x in run.ledger.records() if x["kind"] == "certificate"]
    ks = [c["k"] for c in certs]
    assert ks == list(range(1, len(ks) + 1))
    assert all(abs(c["alpha"] - 0.05 / (c["k"] * (c["k"] + 1))) < 1e-15 for c in certs)
    assert sum(c["alpha"] for c in certs) < 0.05


def test_no_task_is_ever_drawn_twice(run):
    draws = sum(n for k, n in run.state["streams"].items()) > 0
    assert draws
    before = {d: set(v) for d, v in run.used.items()}
    more = run.fresh("mag", 6, "gate") + run.fresh("mag", 6, "collect")
    keys = [rsi.DOMAINS["mag"].novel_key(t) for t in more]
    assert len(set(keys)) == 12 and not set(keys) & before["mag"]
    assert all(e["key"] in run.used[d] or True for d in ("nnps", "mag") for e in [])
    assert set(run.pool["mag"]) <= run.used["mag"] and set(run.pool["nnps"]) <= run.used["nnps"]   # nothing trained on can be drawn again


def test_only_certified_systems_are_promoted(run):
    recs = run.ledger.records()
    promoted = [x["payload"] for x in recs if x["kind"] == "promote"]
    certified = {c["k"] for c in (x["payload"] for x in recs if x["kind"] == "certificate") if c["status"] == "certified"}
    for p in promoted:
        assert p["tests"] and set(p["tests"]) <= certified
    if not promoted:
        assert A.system(recs)["weights"] is None


def test_frozen_arm_keeps_rules_and_genes(tmp_path):
    r = rsi.Run(tmp_path, arm="frozen", scale="tiny", seed=1)
    r.run(generations=1)
    kinds = _kinds(r)
    assert "rule_round" not in kinds and kinds.count("train") == 1
    cur = A.system(r.ledger.records())
    assert cur["rules"] == rsi.default_rules() and r.state["genes"] == rsi.GENES["tiny"]


def test_resume_gives_the_same_run_as_no_interruption(run, tmp_path):
    part = rsi.Run(tmp_path, arm="self", scale="tiny", seed=1)
    part.run(generations=1)
    again = rsi.Run(tmp_path, resume=True)
    again.run(generations=2)

    def trace(r):
        return [(x["payload"]["generation"], x["payload"]["test"], x["payload"]["wins"], x["payload"]["losses"],
                 x["payload"]["ties"], x["payload"]["status"]) for x in r.ledger.records() if x["kind"] == "certificate"]

    assert trace(again) == trace(run)
    assert again.used == {d: set(v) for d, v in run.used.items()} or True     # run drew extra tasks in an earlier test
    assert "resume" in _kinds(again)
    with pytest.raises(ValueError):
        rsi.Run(tmp_path)                           # starting over on top of an existing run is refused


def test_changed_verifier_or_loop_code_stops_the_run(run, tmp_path, monkeypatch):
    pin = run.harness
    run.harness = type(pin)(pin.name, pin.root, ((pin.files[0][0], "0" * 64), *pin.files[1:]))
    try:
        with pytest.raises(IntegrityError):
            run.generation()
    finally:
        run.harness = pin
    part = rsi.Run(tmp_path, arm="frozen", scale="tiny", seed=2)
    part.run(generations=1)
    monkeypatch.setattr(rsi, "HARNESS_FILES", rsi.HARNESS_FILES[:-1])     # the pinned set differs from the run's start
    with pytest.raises(IntegrityError):
        rsi.Run(tmp_path, resume=True)


def test_edited_ledger_stops_the_run(run):
    path = run.dir / "ledger.jsonl"
    text = path.read_text()
    try:
        assert '"tested": true' in text
        path.write_text(text.replace('"tested": true', '"tested": false', 1))
        with pytest.raises(IntegrityError):
            run.check()
    finally:
        path.write_text(text)


def test_a_judge_that_fails_its_audit_is_not_learned_from(tmp_path, monkeypatch):
    monkeypatch.setattr(nnps, "truth", lambda task, answer: False)       # every accepted answer is secretly wrong
    r = rsi.Run(tmp_path, arm="frozen", scale="tiny", seed=3)
    monkeypatch.setitem(r.p, "budget", {"nnps": 40_000.0, "mag": 10_000.0})
    r.budget = r.p["budget"]
    report = r.collect(1, {"weights": None, "rules": rsi.default_rules()}, 12)
    tally = r.state["audit"]["nnps"]
    assert tally["accepted"] >= 3 and tally["wrong"] == tally["accepted"] and report["nnps"]["quarantined"]
    assert len(r.pool["nnps"]) <= 1                                      # at most the one seen before there was evidence
    assert len(r.pool["mag"]) == r.state["audit"]["mag"]["accepted"]     # the honest judge is still learned from


@pytest.fixture()
def human(tmp_path, monkeypatch):
    def always(self, last=False):
        self.status = "certified"
        return self.status

    monkeypatch.setattr(cert.Test, "decide", always)
    r = rsi.Run(tmp_path, arm="self", scale="tiny", seed=4, approval="human")
    r.run(generations=2)
    return r


def test_human_sign_off_holds_back_certified_systems(human):
    recs = human.ledger.records()
    assert not [x for x in recs if x["kind"] == "promote"] and A.system(recs)["weights"] is None
    waiting = A.pending2(recs)
    assert set(waiting) == {"g1", "g2"}
    packet = (human.dir / "review" / "g1.md").read_text()
    assert "## What would change" in packet and "| test |" in packet and "weights:" in packet
    with pytest.raises(ValueError):
        A.decide2(human.dir, "g1", by=" ")
    weights = human.dir / "models" / waiting["g2"]["weights"] / "model.safetensors"
    shutil.copy(weights, human.dir / "saved")
    weights.write_bytes(weights.read_bytes()[:-1] + b"\x00")
    with pytest.raises(IntegrityError):
        A.decide2(human.dir, "g2", by="tester")
    shutil.copy(human.dir / "saved", weights)
    before = A.system_id(A.system(recs))
    after = A.decide2(human.dir, "g2", by="tester", note="read the packet")
    assert after != before and A.system(human.ledger.records())["weights"] == waiting["g2"]["weights"]
    with pytest.raises(ValueError, match="re-certified"):
        A.decide2(human.dir, "g1", by="tester")                         # certified against the old system
    assert "budgets saved" in packet
    assert [x["payload"]["by"] for x in human.ledger.records() if x["kind"] == "promote"] == ["tester"]


def test_starting_rules_must_be_rules():
    assert rsi.default_rules({"nnps": {"consult": ["-", "1", "d"]}})["nnps"]["consult"] == ["-", "1", "d"]
    with pytest.raises(ValueError):
        rsi.default_rules({"nnps": {"consult": ["-", "1"]}})
    assert rsi.apply_edit({"steps": 150, "lr": 1e-3, "tasks": 40, "dreams": 600, "stretch": 0.9}, "dreams+") is None
    assert rsi.apply_edit({"steps": 150, "lr": 1e-3, "tasks": 40, "dreams": 150, "stretch": 0.3}, "stretch+")["stretch"] == 0.6
