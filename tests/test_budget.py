"""Accounting at exact boundaries, including cached and unpaid operations."""
import math

import numpy as np
import pytest

from axiom_loop import cert, engine, model, rsi
from axiom_loop.core import IntegrityError, Ledger


def leaf(seen):
    return engine.TaskCtx("test", [1], engine.Grammar((2,), (0,), 1),
                          lambda p: seen.append(p) is None, 7)


@pytest.mark.parametrize("budget", [0, 19, 20, 23, 24, 30.99, 31, 32])
def test_no_credit_or_judge_call_beyond_budget(budget):
    seen = []
    c = leaf(seen)
    for _ in range(2):
        r = engine.search(c, rsi.UNIFORM, ("L",), ("1",), budget)
        assert r.solved == (budget >= 31)
        assert r.cost == (31 if r.solved else budget + 1)
        assert r.spent == 20 * r.expands + 4 * r.pops + 7 * r.verifies <= budget
    assert seen == ([(0,)] if budget >= 31 else [])


@pytest.mark.parametrize("bag", [True, False])
def test_forward_must_fit_even_if_cached(bag):
    class Spy(model.UniformScorer):
        is_model = True
        factor = 1
        calls = 0

        def dist(self, ids, allowed):
            self.calls += 1
            return np.ones(1)

    c = leaf([])
    c.bag_prompt = [2, 1]
    spy = Spy()
    cost = 20 + engine.fwd_ticks(2 if bag else 1, 1)
    for budget, calls in [(cost - 1, 0), (cost + 11, 1), (cost - 1, 1)]:
        r = engine.search(c, spy, ("L",), ("L",) if bag else ("1",), budget)
        assert spy.calls == calls and r.forwards == int(budget >= cost)
        assert r.solved == (budget >= cost + 11)


def test_uniform_templates_preserve_explicit_order_across_rules():
    class Equal(model.UniformScorer):
        is_model = True
        factor = 0

    g = engine.Grammar((2, 3, 4), (2, 0, 0), 7)
    for priority in [("L",), ("-", "L", "o"), ("max", "H", "U"), ("*", "l", "d")]:
        def replay(scorer):
            seen = []
            c = engine.TaskCtx("test", [1], g, lambda a: seen.append(a), 1)
            r = engine.search(c, scorer, priority, ("1",), 100_000,
                              costs=dict(engine.TICKS, fwd0=0))
            assert r.verifies == len(set(seen)) == 102
            return seen
        assert replay(Equal()) == replay(rsi.UNIFORM)


@pytest.mark.parametrize("bad", [math.nan, math.inf, -1.0])
def test_invalid_numbers_cannot_win(bad):
    with pytest.raises(ValueError):
        engine.search(leaf([]), rsi.UNIFORM, ("L",), ("1",), bad)
    with pytest.raises(ValueError):
        cert.AlphaSpender(bad)
    with pytest.raises(ValueError):
        cert.MeanE().add([0], [1], bad)
    if not math.isfinite(bad):
        with pytest.raises(ValueError):
            cert.MeanE().add([bad], [1], 10)


def test_incomplete_pairs_refused():
    with pytest.raises(ValueError):
        cert.MeanE().add([1], [], 1)
    with pytest.raises(ValueError):
        cert.SignE().add([], [1])


def test_compare_and_append_refuses_concurrent_decision(tmp_path):
    a = Ledger(tmp_path / "ledger")
    b = Ledger(a.path)
    a.append_many([("approval", {}), ("promote", {})], expected_head=a.head)
    with pytest.raises(IntegrityError):
        b.append_many([("rejection", {})], expected_head=b.head)
    assert [r["kind"] for r in Ledger(a.path).records()] == ["approval", "promote"]
