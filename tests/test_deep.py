"""Experimental solvers must never bypass the original exact verifiers."""
from fractions import Fraction
import random
import subprocess

import numpy as np
import pytest

from axiom_loop import transfer_study
from axiom_loop.core import IntegrityError
from axiom_loop.deep import cohorts, laws, programs, study
from axiom_loop.domains import apedp, maggrav as mag, nnps
from axiom_loop.research import train, verify


@pytest.fixture(scope="module")
def executable(tmp_path_factory):
    return programs.build(tmp_path_factory.mktemp("native") / "search")


def test_native_matches_every_primitive(executable):
    rng = random.Random(199)
    for op in range(24):
        xs = [rng.choices(range(-9, 10), k=8) for _ in range(5)]
        task = {"ins": xs, "outs": [verify.execute((op,), x) for x in xs]}
        answer, steps = programs.search(executable, task, length=1, transitions=1000)
        assert answer and len(answer) == 2 and steps <= 1000
        assert nnps.verify(task, answer[:-1])


def test_native_join_and_budget(executable):
    task = nnps.dream((4, 18, 7, 23, 24), random.Random(154))
    assert programs.search(executable, task, transitions=10) == (None, 10)
    answer, n = programs.search(executable, task, length=5)
    assert answer and verify.replay("nnps", task, answer) and 0 < n <= 2000000
    with pytest.raises(ValueError):
        programs.search(executable, task, width=12001)
    with pytest.raises(ValueError):
        programs.search(executable, dict(task, ins=[[1]]))
    malformed = subprocess.run([executable], input="5 6 300 13", text=True)
    assert malformed.returncode == 2


def test_reject_incorrect_native_proposal(executable, monkeypatch):
    task = {"ins": [[1, 2]]*5, "outs": [[2, 1]]*5}
    monkeypatch.setattr(subprocess, "run", lambda *args, **kw: subprocess.CompletedProcess([], 0, "47 2"))
    with pytest.raises(IntegrityError):
        programs.search(executable, task)


def test_laws_positive_domain_and_values():
    atlas = laws.Atlas(7)
    au = mag._au()
    for i, values in enumerate(atlas.values):
        tokens = atlas.tokens(i)
        tree = mag.to_tree(mag.to_answer(tokens))
        au.validate(tree, 7)
        assert bool(au.positive(tree)) == bool(atlas.positive[i])
        assert np.allclose(values, [float(au.value(tree, r, s)) for r, s in mag.TRAIN_RS])
    with pytest.raises(ValueError):
        laws.Atlas(22)


def test_missing_sibling_and_frozen_holdout():
    # Build a genuinely composite law without consulting any generator labels.
    answer = (0, 1, 4, 0, 4, 5, 2, 1, 5, 5, 0, 4, 1, 4, 5)
    t = train.law_task(answer, random.Random(49))
    found, probes, checked = laws.search(t, 15)
    assert found and verify.replay("mag", t, found)
    assert 0 < len(found) <= 15 and 0 < checked < probes
    t["holdout"][0][-2:] = ["0", "0"]
    assert laws.search(t, 15) == (None, probes, checked)
    with pytest.raises(ValueError):
        laws.search(dict(t, train=t["train"][::-1]))


def test_large_draws_exact_and_reproducible():
    args = (73, "mag", 32)
    rows = cohorts.draws(args)
    assert rows == cohorts.draws(args)
    assert len({mag.key(t) for t in rows}) == 32
    import ast
    au = mag._au()
    for t in rows:
        law = ast.literal_eval(t["hidden"]["law"])
        scale = Fraction(t["hidden"]["scale"])
        expected = [mag._enc(x) for x in mag._rows(au, law, scale, mag.TRAIN_RS, "train-")]
        assert expected == t["train"]
        assert mag.verify(t, mag.from_tree(law))


def test_transfer_expansion_is_bounded():
    from types import SimpleNamespace
    index = SimpleNamespace(macros=[(1, 4, 5)], answers=[(0, 3, 5)])
    formulas = transfer_study.expand(index)
    assert all(len(t) <= 5 and apedp.formula(t) for t in formulas)
    X = np.random.default_rng(515).uniform(1, 5, (80, 2))
    t = transfer_study.rank(formulas, X, np.sin(X[:, 0] + .7), limit=3)
    assert len(t) == 3 and "sin" in apedp.formula(t[0])
    with pytest.raises(ValueError):
        transfer_study.rank(formulas, X, [float("nan")]*len(X))


def test_fallback_is_optional():
    from types import SimpleNamespace
    result = SimpleNamespace(answer=(1, 24))
    controller = SimpleNamespace(solve=lambda *args, **kwargs: result)
    assert study.solve(None, controller, {"nnps": 60}, "nnps", {}, False) == (result, result.answer, {})


def test_retries_require_exact_set_and_hidden_score():
    from axiom_loop.deep_audit import check_retries
    t = nnps.make_tasks(21, 1)[0]
    a = [*t["hidden"]["prog"], 24]
    tasks = [t, t]
    base = [[1, a], [60001, None]]
    row = [1, a, True, {"transitions": 50}]
    assert check_retries("nnps", tasks, base, [row])["correct"] == 1
    for changes in ([], [row, row], [[0, *row[1:]]], [[1, a, False, row[3]]],
                    [[1, a, True, {"transitions": 500001}]]):
        with pytest.raises(IntegrityError):
            check_retries("nnps", tasks, base, changes)


def test_native_alternate_can_handle_empty_outputs(executable):
    xs = [[-4, -1], [3, 5], [2, -3, 0], [1], [-7]]
    t = {"ins": xs, "outs": [verify.execute((12,), x) for x in xs]}
    answer, n = programs.search(executable, t, length=5, alternate=True)
    assert answer and n > 0 and nnps.verify(t, answer[:-1])
