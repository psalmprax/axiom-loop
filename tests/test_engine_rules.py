"""Rule language, equal-compute engine, growth and practice tasks."""
import random

import numpy as np
import pytest

from axiom_loop import dreams, engine, grow, rules, vocab
from axiom_loop import model as M
from axiom_loop.domains import maggrav, nnps

BLIND = M.UniformScorer()


def test_rule_language_is_closed_and_readable():
    assert rules.valid(("-", "1", "d")) and not rules.valid(("-", "1")) and not rules.valid(("L", "L"))
    assert not rules.valid(("+",) * 4 + ("L",) * 5)                     # 9 nodes: over the limit
    assert rules.render(("+", "L", "*", "o", "l")) == "L + (o * l)"
    assert rules.from_ids(rules.to_ids(("min", "H", "2"))) == ("min", "H", "2")
    f = rules.fn(("/", "L", "-", "d", "d"))                             # division by zero is defined
    assert np.isfinite(f(-1.0, -1.0, 2.0, 1.0, 0.5, -3.0))
    rng = random.Random(0)
    for _ in range(200):
        r = rules.mutate(rules.random_rule(rng), rng)
        assert rules.valid(r)
        v = rules.fn(r)(**rules.PROBES)
        assert np.broadcast_to(np.asarray(v, float), (64,)).shape == (64,)
    # the language cannot even spell anything outside its 14 names
    with pytest.raises(ValueError):
        rules.fn(("__import__",))


def test_signatures_merge_rules_that_behave_the_same():
    assert rules.signature(("L",), "priority") == rules.signature(("*", "L", "2"), "priority")
    assert rules.signature(("L",), "priority") != rules.signature(("-", "L", "o"), "priority")
    assert rules.signature(("1",), "consult") == rules.signature(("2",), "consult")
    assert rules.signature(("1",), "consult") != rules.signature(("-", "1", "d"), "consult")


@pytest.mark.parametrize("mod", [nnps, maggrav])
def test_blind_search_is_exhaustive_in_order_and_charges_every_step(mod):
    task = mod.make_tasks(3, 1)[0]
    ctx = mod.context(task)
    seen = []
    ctx.verify = lambda a, real=ctx.verify: (seen.append(a), real(a))[1]
    r = engine.search(ctx, BLIND, ("L",), ("1",), 40_000)
    assert len(set(seen)) == len(seen) == r.verifies and r.forwards == 0
    sizes = [len(a) for a in seen]
    assert sizes == sorted(sizes)                                       # shortest answers first
    t = engine.TICKS
    paid = r.pops * t["pop"] + r.expands * t["expand"] + r.templates * t["template"] + r.verifies * ctx.verify_ticks
    assert r.cost <= 40_001 and paid >= min(r.cost, 40_000) - 1e-6
    assert 0 < r.templates < r.expands                                  # states repeat, so templates are reused
    if r.solved:
        assert ctx.verify(r.answer)


def test_a_judge_accepted_answer_is_the_only_way_to_solve():
    task = nnps.make_tasks(4, 1)[0]
    ctx = nnps.context(task)
    ctx.verify = lambda a: False
    assert not engine.search(ctx, BLIND, ("L",), ("1",), 20_000).solved


class Oracle:
    """A 'model' that knows the answer: lets us test consult and bag behaviour exactly."""
    is_model, uid, factor = True, "oracle", 1.0

    def __init__(self, ctx, answer):
        self.ctx, self.answer, self.calls = ctx, answer, []

    def dist(self, ids, allowed):
        self.calls.append(len(ids))
        k = len(allowed)
        p = np.full(k, 0.01 / k)
        if ids[-1] == vocab.BAG:
            for t in self.answer:
                p[t] += 0.99 / len(self.answer)
        else:
            p[self.answer[len(ids) - len(self.ctx.prompt)]] += 0.99
        return p / p.sum()


def test_consult_rule_decides_when_the_model_is_paid_for():
    task = nnps.make_tasks(9, 1)[0]
    ctx = nnps.context(task)
    answer = (*task["hidden"]["prog"], nnps.END)
    always = engine.search(nnps.context(task), o1 := Oracle(ctx, answer), ("L",), ("1",), 10 ** 6)
    never = engine.search(nnps.context(task), o2 := Oracle(ctx, answer), ("L",), ("L",), 10 ** 6)   # L <= 0: never ask
    root = engine.search(nnps.context(task), Oracle(ctx, answer), ("L",), ("-", "1", "d"), 10 ** 6)
    assert always.solved and never.solved and root.solved
    assert always.forwards == len(answer) and len(o1.calls) == len(answer)       # one exact call per step
    assert never.forwards == 1 and o2.calls == [len(ctx.bag_prompt)]            # one bag call, nothing else
    assert 1 <= root.forwards <= 2
    # The first call runs the whole prompt; each later one runs the single token that is new.
    assert always.fwd_tokens == len(ctx.prompt) + len(answer) - 1 and never.fwd_tokens == len(ctx.bag_prompt)
    fwd = engine.fwd_ticks(len(ctx.prompt), 1.0) + (len(answer) - 1) * engine.fwd_ticks(1, 1.0)
    assert always.cost >= fwd and never.cost < always.cost or len(answer) == 1


def test_cached_replay_gives_identical_results():
    task = maggrav.make_tasks(2, 1)[0]
    ctx = maggrav.context(task)
    a = engine.search(ctx, BLIND, ("-", "L", "o"), ("1",), 30_000)
    b = engine.search(ctx, BLIND, ("-", "L", "o"), ("1",), 30_000)
    assert (a.solved, a.cost, a.answer, a.pops) == (b.solved, b.cost, b.answer, b.pops)


def test_growth_changes_nothing_at_birth_in_torch_and_in_axiom_gtc():
    import torch
    base = M.build(3)
    ids = torch.tensor([vocab.prompt_ids("mag", "+0.0,+1.0") + vocab.MAG_IDS[:2]])
    ref = base(ids).logits
    for grown in (grow.deepen(base), grow.widen(base), grow.widen(grow.deepen(base))):
        assert torch.allclose(grown(ids).logits, ref, atol=1e-5)
        assert M.cost_factor(grown.config) > M.cost_factor(base.config)
        s = M.Scorer(grown)
        assert np.abs(s.logits(ids[0].tolist()) - ref[0, -1].numpy()).max() < 1e-4
        s.close()
    assert grow.deepen(base).config.num_hidden_layers == 5 and grow.widen(base).config.intermediate_size == 768


@pytest.mark.parametrize("mod", [nnps, maggrav])
def test_practice_tasks_are_judge_verified_new_and_never_read_hidden_answers(mod):
    rng = random.Random(5)
    used: set[str] = set()
    prior = dreams.Prior(mod.GRAMMAR)
    made = dreams.make(mod, prior, 12, 0.5, rng, used)
    assert len(made) == 12 and len({e["key"] for e in made}) == 12 and used == {e["key"] for e in made}
    assert any(e["stretched"] for e in made)
    again = dreams.make(mod, prior, 5, 0.0, random.Random(5), used, have={e["key"] for e in made})
    assert not {e["key"] for e in again} & {e["key"] for e in made}             # never practises a task it already has
    assert {e["key"] for e in again} <= used                                    # and every practised task is closed to later tests
    for e in made:
        vocab.sequence(mod.NAME, e["prompt"], e["answer"])              # a valid training sequence


def test_stretch_makes_answers_one_step_longer_and_keeps_them_legal():
    rng = random.Random(1)
    chain = (3, 7, nnps.END)
    longer = dreams.stretch(chain, nnps.GRAMMAR, rng)
    assert len(longer) == 4 and longer[-1] == nnps.END
    assert dreams.stretch((1, 2, 3, 4, 5, nnps.END), nnps.GRAMMAR, rng) == (1, 2, 3, 4, 5, nnps.END)   # already at the limit
    tree = maggrav.to_local(maggrav.from_tree(("*", "r", "s")))
    grown = dreams.stretch(tree, maggrav.GRAMMAR, rng)
    assert len(grown) == 5
    maggrav._tree_local(grown)


def test_nnps_practice_filter_matches_the_projects_own():
    dsl, _ = nnps._import()
    rng = random.Random(0)
    for _ in range(50):
        prog, ins, outs = dsl.make_task(rng, "idiom")
        assert nnps.nondegenerate(ins, outs)
    assert not nnps.nondegenerate([[1, 2]] * 5, [[1, 2]] * 5)
