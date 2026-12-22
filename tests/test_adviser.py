"""Memory is allowed to change order, never acceptance or the available budget."""
import json
from pathlib import Path
import random

import numpy as np
import pytest

from axiom_loop.core import IntegrityError, digest, file_digest
from axiom_loop.discovery import adviser, advice_trial, campaign, programs, replay, solve
from axiom_loop.domains import nnps
from axiom_loop.research import stress
from axiom_loop.synthesis.scale import pins


def problem():
    xs = [[3, 5, 1], [1, 0, 4], [3, 8], [-9, 0], [1, 2]]
    ys = [x[::-1] for x in xs]
    return dict(ins=xs, outs=ys, feat=nnps._import()[0].features(xs, ys))


def test_writes_reorder_only_and_freeze():
    t = problem()
    bank = [[1], [0], [2]]
    memory = adviser.Adviser({"try": bank})
    for mode in adviser.MODES:
        assert memory.rank(t["feat"], mode) == bank
    for _ in range(5):
        memory._observe(t, [0])
    assert memory.rejects == memory.hits == 5
    assert memory.rank(t["feat"], "plain") == bank
    for mode in ("lookup", "fast"):
        ordered = memory.rank(t["feat"], mode)
        assert sorted(ordered) == sorted(bank) and ordered[0] == [0]
        assert sorted(memory.first_moves(t["feat"], mode)) == list(range(nnps.END))
    memory._observe(t, [0], remember=True)
    frozen = memory.weights.copy()
    memory.freeze()
    assert memory.stats()["review_updates"] == 1
    assert np.array_equal(frozen, memory.weights)
    assert not np.array_equal(memory.rehearsed, frozen)
    assert not memory.rehearsed.flags.writeable and not memory.review
    with pytest.raises(RuntimeError):
        memory.freeze()
    with pytest.raises(RuntimeError):
        memory._observe(t, [0])
    assert not memory.weights.flags.writeable
    assert adviser.attempt(t, bank[:1]) == (None, 1)
    assert adviser.attempt(t, memory.rank(t["feat"], "fast")[:1]) == ([0], 1)


def test_disagreement_fails_closed(monkeypatch):
    monkeypatch.setattr(adviser.verify, "replay", lambda *args: False)
    with pytest.raises(IntegrityError):
        adviser.attempt(problem(), [[0]])


def test_verified_restore_and_read_only_cli(tmp_path):
    folder = tmp_path / "campaign"
    campaign.run(folder, rounds=2, seed=39, batch=35, gate=8, monitor=10)
    before = {p: file_digest(p) for p in folder.iterdir()}
    pin = pins("nnps")
    a, _, used = adviser.restore(folder, pin)
    b, _, _ = adviser.restore(folder, pin)
    assert len(used) == 1000 + 2*(35+8)
    assert a.writes == 70 and np.array_equal(a.weights, b.weights)
    assert a.review_count == 70 and np.array_equal(a.rehearsed, b.rehearsed)
    early, _, keys = adviser.restore(folder, pin, write_rounds=1)
    assert early.writes == 35 and keys == used
    assert not np.array_equal(a.weights, early.weights)
    with pytest.raises(ValueError):
        adviser.restore(folder, pin, write_rounds=3)
    t = problem()
    for mode in adviser.MODES:
        x = solve.solve(tmp_path, "nnps", t, "tree", limit=16, advice=mode)
        assert x["details"]["attempts"] <= 16
        poisoned = dict(t, feat=[0]*15, hidden={"prog": [2]})
        assert solve.solve(tmp_path, "nnps", poisoned, "tree", limit=16, advice=mode) == x
    assert before == {p: file_digest(p) for p in folder.iterdir()}
    for limit in (True, 0, 65):
        with pytest.raises(ValueError):
            solve.solve(tmp_path, "nnps", t, "tree", limit=limit)
    with pytest.raises(ValueError):
        solve.solve(tmp_path, "nnps", t, "standard", advice="fast")
    campaign.pointer(folder, 1).write_text("{}")
    with pytest.raises(IntegrityError):
        adviser.restore(folder, pin)


def test_hierarchy_accepts_only_permutations(tmp_path):
    exe = programs.build(tmp_path / "native")
    t = problem()
    for order in ([0]*24, list(range(23)), list(range(23)) + [True]):
        with pytest.raises(ValueError):
            programs.solve(exe, t, [], order=order)
    row = programs.solve(exe, t, [], order=list(reversed(range(nnps.END))), budget=10000)
    assert row["answer"] and all(w["steps"] <= 10000 for w in row["work"])
    assert replay.walk(row["proof"], t["ins"], []) == (row["answer"], t["outs"])


def test_paired_trial_no_overwrite(tmp_path):
    folder, dest = tmp_path / "campaign", tmp_path / "trial.json"
    campaign.run(folder, rounds=11, batch=12, gate=10, monitor=5)
    advice_trial.trial(folder, dest, n=20, long_n=2, budget=200, workers=1)
    result = json.loads(dest.read_text())
    for name in ("general", "held_program"):
        part = result[name]
        assert len({r["visible"] for r in part["full"].values()}) == 1
        for mode, r in part["top16"].items():
            assert r["correct"] <= part["full"][mode]["correct"]
            assert r["work"] <= 16*20
            assert r["correct"] == part["top16"]["plain"]["correct"] + r["wins"] - r["losses"]
    assert result["memory"]["review_updates"] == 120
    assert result["memory"]["episodes"] == 132
    old = result["retention"]
    assert old["n"] > 0 and old["prefix"] == 10
    for counts in old["top16"].values():
        assert counts["after"] - counts["before"] == counts["gained"] - counts["lost"]
    assert old["top16"]["plain"]["lost"] == old["top16"]["plain"]["gained"] == 0
    assert advice_trial.summary(result["long25"]["rows"]) == result["long25"]["full"]
    with pytest.raises(ValueError):
        advice_trial.trial(folder, dest)


def test_replay_published_long_answers():
    folder = Path(__file__).resolve().parents[1] / "runs" / "discovery"
    for name in ("advice", "advice-replication", "advice-confirmation"):
        report = json.loads((folder / f"{name}.json").read_text())
        long = report["long25"]
        rng = random.Random(report["seed"] + 4)
        used = set()
        cases = [stress.shifted("nnps", 25, rng, used) for _ in range(long["n"])]
        assert digest(cases) == long["tasks"]
        assert digest(long["rows"]) == long["predictions"]
        assert advice_trial.summary(long["rows"]) == long["full"]
        for task, row in zip(cases, long["rows"], strict=True):
            assert set(row) == set(adviser.MODES)
            for work, p, correct in row.values():
                assert 0 < work <= 3 * report["budget_per_mode"]
                assert p is None or programs.checked(p, [task], 25)
                assert correct == bool(p and nnps.truth(task, [*p, nnps.END]))
