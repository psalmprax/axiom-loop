"""The prompt-reusing scorer gives the plain scorer's numbers, and a search cannot tell them apart."""
import random

import numpy as np
import pytest

from axiom_loop import model as M, rsi
from axiom_loop.domains import maggrav, nnps
from axiom_loop.representation import reuse


@pytest.fixture(scope="module")
def model():
    return M.build(0, num_hidden_layers=2)


def queries(seed, vocabulary, count=120):
    """Queries as a best-first search makes them: one prompt, partial answers that branch and return."""
    rng = random.Random(seed)
    prompt = [rng.randrange(vocabulary) for _ in range(rng.randint(8, 30))]
    partials = [()]
    out = [list(prompt)]
    for _ in range(count):
        parent = rng.choice(partials)
        child = (*parent, rng.randrange(vocabulary))
        if len(child) <= 6:
            partials.append(child)
        out.append(prompt + list(child))
    return out


@pytest.mark.parametrize("rewind", [False, True])
def test_logits_are_bit_identical_and_fewer_tokens_are_run(model, rewind):
    plain = reuse.PlainScorer(model, uid="plain")
    try:
        if rewind and not plain.engine.__class__.__dict__.get("supports_rewind"):
            pytest.skip("the native engine in use has no rewind call")
        if rewind and not plain.engine.supports_rewind():
            pytest.skip("the native library in use has no rewind call")
        fast = reuse.ReusingScorer(model, uid="fast", rewind=rewind, check=True)
        try:
            assert fast.reuse and fast.rewind is rewind
            for seed in range(4):
                for query in queries(seed, model.config.vocab_size):
                    assert np.array_equal(fast.logits(query), plain.logits(query))
                    allowed = list(range(5, 40))
                    assert np.array_equal(fast.dist(query, allowed), plain.dist(query, allowed))
            assert fast.forwards == plain.forwards
            assert 0 < fast.tokens_run < fast.tokens_asked
            assert fast.saved() > (0.5 if rewind else 0.0)       # without rewind only straight continuations are saved
            before = fast.forwards
            fast.logits(queries(0, model.config.vocab_size)[3])           # answered from the cache
            assert fast.forwards == before
        finally:
            fast.close()
    finally:
        plain.close()


def test_errors_leave_the_scorer_usable_and_in_step(model):
    plain, fast = reuse.PlainScorer(model, uid="plain"), reuse.ReusingScorer(model, uid="fast")
    try:
        good = queries(7, model.config.vocab_size, 6)
        for query in good[:3]:
            assert np.array_equal(fast.logits(query), plain.logits(query))
        bad = good[2] + [model.config.vocab_size + 5]                     # not a token
        for scorer in (plain, fast):
            with pytest.raises(ValueError):
                scorer.logits(bad)
        too_long = [1] * 300                                              # beyond the engine's capacity
        for scorer in (plain, fast):
            with pytest.raises(ValueError):
                scorer.logits(too_long)
        for query in good[3:]:
            assert np.array_equal(fast.logits(query), plain.logits(query))
        fast.forget()
        assert fast.held == () and np.array_equal(fast.logits(good[1] + [3]), plain.logits(good[1] + [3]))
    finally:
        plain.close()
        fast.close()


def test_a_build_that_is_not_exact_reuses_nothing(model, monkeypatch):
    monkeypatch.setattr(reuse.ReusingScorer, "_exact", lambda self, vocabulary: False)
    plain, fast = reuse.PlainScorer(model, uid="plain"), reuse.ReusingScorer(model, uid="fast")
    try:
        assert not fast.reuse
        for query in queries(2, model.config.vocab_size, 30):
            assert np.array_equal(fast.logits(query), plain.logits(query))
        assert fast.tokens_run == fast.tokens_asked and fast.saved() == 0
    finally:
        plain.close()
        fast.close()


def test_asking_for_rewind_without_it_is_refused(model, monkeypatch):
    plain = reuse.PlainScorer(model, uid="plain")
    engine_class = plain.engine.__class__
    plain.close()
    monkeypatch.setattr(engine_class, "supports_rewind", lambda self: False, raising=False)
    with pytest.raises(ValueError):
        reuse.ReusingScorer(model, rewind=True)
    fast = reuse.ReusingScorer(model)
    try:
        assert fast.rewind is False and fast.reuse
    finally:
        fast.close()


def test_the_search_makes_the_same_decisions(model):
    tasks = {"nnps": (nnps, nnps.make_tasks(11, 4)), "mag": (maggrav, maggrav.make_tasks(11, 3))}
    default = rsi.default_rules()
    rule_sets = {"default": {d: (default[d]["priority"], default[d]["consult"]) for d in tasks},
                 "every step": {d: (("L",), ("1",)) for d in tasks}}
    report = reuse.compare(model, tasks, rule_sets, {"nnps": 20_000.0, "mag": 30_000.0}, rounds=1, check=True)
    assert report["reuse"]
    for name, row in report["rules"].items():
        assert row["tasks"] == 7 and row["plain_seconds"] > 0 and row["reusing_seconds"] > 0, name
    assert report["rules"]["every step"]["model_calls"] > 0
    assert report["rules"]["every step"]["tokens_saved"] > 0
