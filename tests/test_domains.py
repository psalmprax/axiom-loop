import random
from fractions import Fraction as Q

import pytest

from axiom_loop import model as M
from axiom_loop import vocab
from axiom_loop.domains import apedp, maggrav, nnps
from axiom_loop.treesearch import best_first


def test_vocab_is_consistent_with_pinned_projects():
    dsl, _ = nnps._import()
    assert dsl.NAMES == vocab.NNPS_OPS
    assert len(set(vocab.TOKENS)) == len(vocab.TOKENS) <= vocab.VOCAB
    with pytest.raises(ValueError):
        vocab.prompt_ids("nnps", "é")


def test_nnps_verify_uses_project_executor():
    t = nnps.make_tasks(5, 1)[0]
    prog = t["hidden"]["prog"]
    assert nnps.verify(t, prog)
    wrong = [(prog[0] + 1) % 24, *prog[1:]]
    dsl, _ = nnps._import()
    assert nnps.verify(t, wrong) == all(dsl.run(wrong, x) == y for x, y in zip(t["ins"], t["outs"]))


def test_nnps_uniform_scorer_reproduces_project_blind_search():
    _, proposers = nnps._import()
    for t in nnps.make_tasks(11, 6):
        ours = proposers.search(nnps.Proposer(M.UniformScorer()), t, 400)
        theirs = proposers.search(proposers.Uniform(), t, 400)
        assert ours == theirs


def _seven_node_task(seed):
    au = maggrav._au()
    rng = random.Random(seed)
    while True:
        t = maggrav.make_tasks(rng.randrange(10 ** 6), 1, max_nodes=7)[0]
        return au, t


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_mag_verifier_accepts_exactly_what_project_propose_and_replay_accept(seed):
    au, t = _seven_node_task(seed)
    train = [maggrav._dec(au, r) for r in t["train"]]
    hold = [maggrav._dec(au, r) for r in t["holdout"]]
    proposal = au.propose(train, 7)
    theirs = {r["expression"]: r["robust"] for r in au.replay(train, hold, proposal)}
    # every tree of the project's grammar, judged one at a time by our verifier
    ours = {}
    for tree in au.grammar(7):
        scale = maggrav.train_interval(au, tree, train)
        if scale is None:
            continue
        e = str(au.sp.cancel(au.symbolic(tree)))
        ours.setdefault(e, maggrav.robust(au, tree, scale, hold))
    assert set(ours) == set(theirs)
    assert ours == theirs


def test_mag_tree_roundtrip_and_overfit_rejection():
    au = maggrav._au()
    t = maggrav.make_tasks(3, 1)[0]
    law = __import__("ast").literal_eval(t["hidden"]["law"])
    toks = maggrav.from_tree(law)
    assert maggrav.to_tree(toks) == law and maggrav.verify(t, toks) and maggrav.correct(t, toks)
    # same training rows, held-out rows from a different law: a train-fit tree must not pass
    other = dict(t, holdout=[[r[0], r[1], r[2], r[3], str(Q(r[4]) * 2), str(Q(r[5]) * 2)] for r in t["holdout"]])
    assert not maggrav.verify(other, toks)


def test_tree_search_respects_grammar_budget():
    seen = 0
    for toks, _ in best_first(M.UniformScorer(), vocab.prompt_ids("mag", "x"), maggrav.ARITY, 5):
        maggrav.to_tree(toks)
        assert len(toks) <= 5
        seen += 1
        if seen > 300:
            break
    assert seen > 100


def test_apedp_formula_and_filters():
    inv = {v: k for k, v in apedp.SYM.items()}
    toks = [inv[x] for x in ["neg", "exp", "/", "c", "a"]]
    assert apedp.formula(toks) == "(-exp((1.0 / a)))"
    assert apedp.usable(toks) == "-exp(1.0/a)"
    assert apedp.usable([inv["c"]]) is None                      # constant
    assert apedp.usable([inv["log"], inv["neg"], inv["a"]]) is None  # complex on the data range
    tasks = apedp.make_tasks(4, 3)
    assert all(apedp._inner_constant(__import__("sympy").sympify(t["hidden"]["law"])) for t in tasks)
