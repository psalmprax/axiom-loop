import json
import subprocess

import pytest

from axiom_loop.core import (FrozenHoldout, IntegrityError, Ledger, PairedResult, VerifierPin, binom_tail,
                             digest, gate)


def test_ledger_chains_and_detects_edits(tmp_path):
    led = Ledger(tmp_path / "l.jsonl")
    led.append("a", {"x": 1})
    head = led.append("b", {"y": 2})
    assert Ledger(tmp_path / "l.jsonl").head == head
    lines = (tmp_path / "l.jsonl").read_text().splitlines()
    rec = json.loads(lines[0])
    rec["payload"]["x"] = 99
    (tmp_path / "l.jsonl").write_text("\n".join([json.dumps(rec), lines[1]]) + "\n")
    with pytest.raises(IntegrityError):
        Ledger(tmp_path / "l.jsonl")


def test_ledger_detects_dropped_record(tmp_path):
    led = Ledger(tmp_path / "l.jsonl")
    for i in range(3):
        led.append("r", {"i": i})
    lines = (tmp_path / "l.jsonl").read_text().splitlines()
    (tmp_path / "l.jsonl").write_text("\n".join([lines[0], lines[2]]) + "\n")
    with pytest.raises(IntegrityError):
        led.verify()


def _repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "judge.py").write_text("def ok(x): return x == 1\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "c"],
                   check=True)
    return tmp_path


def test_pin_refuses_edited_or_uncommitted_verifier(tmp_path):
    repo = _repo(tmp_path)
    pin = VerifierPin.create("p", repo, ["judge.py"])
    pin.check()
    (repo / "judge.py").write_text("def ok(x): return True\n")
    with pytest.raises(IntegrityError):
        pin.check()
    with pytest.raises(IntegrityError):
        VerifierPin.create("p", repo, ["judge.py"])


def test_pin_refuses_moved_commit(tmp_path):
    repo = _repo(tmp_path)
    pin = VerifierPin.create("p", repo, ["judge.py"])
    (repo / "other.txt").write_text("x")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "d"],
                   check=True)
    with pytest.raises(IntegrityError):
        pin.check()


def test_holdout_seal_and_disjointness():
    tasks = [{"q": i, "hidden": i * 2} for i in range(5)]
    h = FrozenHoldout.freeze("d", tasks, lambda t: digest(t["q"]))
    h.check()
    h.assert_disjoint([digest(10), digest(11)])
    with pytest.raises(IntegrityError):
        h.assert_disjoint([digest(3)])
    h.tasks[0]["q"] = 42
    with pytest.raises(IntegrityError):
        h.check()
    with pytest.raises(IntegrityError):
        FrozenHoldout.freeze("d", [{"q": 1}, {"q": 1}], lambda t: digest(t["q"]))


def test_sign_test_is_exact():
    assert binom_tail(0, 0) == 1.0
    assert binom_tail(5, 5) == 1 / 32
    assert abs(binom_tail(8, 10) - 56 / 1024) < 1e-15
    r = PairedResult.from_costs("d", [5, 5, 5, 5, 5, 5], [1, 1, 1, 1, 1, 9])
    assert (r.wins, r.losses, r.ties) == (5, 1, 0)
    assert abs(r.p_better - 7 / 64) < 1e-15


def test_gate_needs_significance_and_blocks_regressions():
    better = PairedResult.from_costs("a", [9] * 10, [1] * 10)          # 10 wins
    worse = PairedResult.from_costs("b", [1] * 6, [9] * 6)             # 6 losses: p = 1/64
    flat = PairedResult.from_costs("c", [3] * 10, [3] * 10)
    assert gate([better, flat])[0]
    ok, why = gate([better, worse])
    assert not ok and "b regressed" in why
    assert not gate([PairedResult.from_costs("a", [9] * 3, [1] * 3)])[0]   # 3 wins only: p = 1/8
