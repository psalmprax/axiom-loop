"""Cross-check the experimental algorithms against the original interpreters."""

from pathlib import Path
import random

import numpy as np
import pytest

from axiom_loop.core import IntegrityError
from axiom_loop.discovery import (adversary, algebra, campaign, egraph, equations, grid,
                                  parallel, programs, replay, transfer)
from axiom_loop.domains import nnps, maggrav as mag
from axiom_loop.synthesis import scale, short
from axiom_loop.research.cohort import load

REPORTS = Path(__file__).resolve().parents[1] / "runs" / "discovery"


def test_symbolic_proof_kernel():
    x = ("+", ("*", "r", "s"), ("*", "r", "r"))
    y = ("*", "r", ("+", "s", "r"))
    twice = ("+", y, y)
    assert egraph.equivalent(x, y)
    assert not egraph.equivalent(x, twice)
    assert algebra.proportional(x, twice)
    assert not algebra.proportional(x, ("+", "s", "r"))
    assert not egraph.equivalent("s", "r")


def test_saturation_and_budget():
    t = ("+", ("*", "r", "s"), ("*", "r", "r"))
    result, proof = egraph.simplify(("/", t, "1"))
    assert proof["final"] < proof["initial"]
    assert egraph.equivalent(t, result)
    graph = egraph.Graph(4)
    root = graph.insert(("+", "r", "s"))
    assert graph.saturate() == "budget"
    assert egraph.equivalent(graph.extract(root), ("+", "r", "s"))
    with pytest.raises(ValueError):
        egraph.simplify(("/", "1", "s"))


def test_project_grid_agreement():
    for a, b in zip(grid.rows(761, 60), scale.mag_rows(761, 60), strict=True):
        assert tuple(a) == tuple(b)


def test_sampling_bounds():
    with pytest.raises(ValueError):
        equations.search([], [], 10)
    with pytest.raises(ValueError):
        grid.run(None, size=10001)


def test_catalogue_expansion():
    library = equations.mine([])
    assert library == []
    a = ("+", "r", "1")
    assert list(equations.contexts(a))
    assert np.allclose(equations.invert(np.array([[2.]*9]), [(0, (3,))]), 1.)


def test_campaign_replay_and_tamper(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    opts = dict(batch=50, gate=30, monitor=20, seed=82)
    campaign.run(a, rounds=1, **opts)
    x = campaign.run(a, rounds=3, **opts)
    y = campaign.run(b, rounds=3, **opts)
    assert x["curve"] == y["curve"] and x["library"] == y["library"]
    assert replay.validate_library(a)["graph"]["nodes"]
    assert x["structural_overlap"] == 0
    campaign.pointer(a, 2).write_text("{}")
    with pytest.raises(IntegrityError):
        campaign.run(a, rounds=4, **opts)
    with pytest.raises(IntegrityError):
        replay.validate_library(a)


def test_parallel_preserves_serial_and_budget(tmp_path):
    tasks = nnps.make_tasks(101, 260)
    programmes = [[i] for i in range(nnps.END)] + [[1, 0], [1, 2]]
    expected = list(short.predict(short.build(tmp_path / "base"), programmes, tasks, False))
    actual = list(short.predict(parallel.build(tmp_path / "new", 3), programmes, tasks, False))
    assert expected == actual
    with pytest.raises(ValueError):
        parallel.build(tmp_path / "bad", 0)


def test_goal_join_and_intermediate_trace(tmp_path):
    binary = programs.build(tmp_path / "hierarchy")
    xs = [[3, 5, 6], [-2, 1, 3], [9, 0], [1, 4], [-5, -4]]
    ys = [[2*v+1 for v in x[::-1]] for x in xs]
    t = dict(ins=xs, outs=ys)
    ops = [(0, 4), (24, 2)]
    record = programs.solve(binary, t, ops, budget=10000)
    assert record["answer"] and record["queries"] == 0
    p, values = replay.walk(record["proof"], xs, ops)
    assert p == record["answer"] and values == ys
    proof = programs.certificate([0, 4, 2], [t], ops)
    assert proof["op"] == 25
    proof["state"] = "corrupt"
    with pytest.raises(IntegrityError):
        replay.walk(proof, xs, ops)
    with pytest.raises(ValueError):
        programs.solve(binary, t, ops, limit=101)


def test_counterexample_is_new_and_informative():
    oracle = lambda x: list(reversed(x))
    bad = programs.teach(oracle, [1], random.Random(901))
    assert nnps.verify(bad, [0]) and not nnps.verify(bad, [1])
    assert programs.teach(oracle, [0], random.Random(901)) is None
    pool = [[1], [1, 3], [3, 4, 5]]
    assert adversary.distinguish([[0], [1]], pool) == [1, 3]
    assert adversary.distinguish([[0], [0]], pool) is None


def test_adversarial_worlds():
    report = adversary.challenge([[1], [2], [0], [9], [10], [14], [15], [20], [19]], n=3)
    assert report["worlds"] == 6 and report["passive"] == 3 and report["active"] >= 3


def test_transfer_signed_two_constants():
    ids = transfer.ID
    tokens = tuple(ids[t] for t in ("+", "sin", "*", "c", "a", "c"))
    # Exercise simultaneous replacement and fit directly on a compact grammar.
    x = np.random.default_rng(42).uniform(1, 5, (120, 2))
    t = tuple(ids[k] for k in ("+", "/", "c", "a", "c"))
    assert np.allclose(transfer.values(tokens, x, [-.4, .25]), np.sin(-.4*x[:, 0])+.25)
    y = -.4/x[:, 0]+.25
    result = transfer.fit([t], x, y, limit=1)
    assert len(result) == 1 and next(iter(result.values()))["loss"] < 1e-6


def test_published_proofs():
    assert replay.audit(REPORTS) == {"programs": 74, "equations": 62, "correct_equations": 50}
    stats = load(REPORTS / "audit.json")
    assert stats["unique"] == 10_000_000
    assert sum(v["correct"] for v in stats["domains"].values()) == stats["correct"]


def test_external_hierarchical_retains_arbitrary_scale(tmp_path):
    from axiom_loop.discovery.solve import solve
    t = next(scale.law_draws(120, 1))
    data = {k: [r[-2:] for r in t[k]] for k in ("train", "holdout")}
    assert solve(tmp_path, "mag", data, "hierarchical")["verified"]
    with pytest.raises(ValueError):
        solve(tmp_path, "mag", data, "hierarchical", limit=32)
