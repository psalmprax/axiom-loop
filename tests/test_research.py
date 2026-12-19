"""Contracts for the opt-in controller and its experiment boundary."""
import json
import random
from fractions import Fraction as Q
from itertools import islice

import numpy as np
import pytest

from axiom_loop import cert, research_audit, rsi
from axiom_loop.core import IntegrityError, Ledger, file_digest
from axiom_loop.domains import apedp, maggrav as mag, nnps
from axiom_loop.research import cohort, discovery, inverse, policy, reference, run, symbolic, train, verify
from axiom_loop.research.controller import Controller
from axiom_loop.research.learning import Archive, Index, Network


def test_independent_execution_and_simplification():
    dsl, _ = nnps._import()
    rng = random.Random(543)
    for i in range(500):
        xs = rng.choices(range(-9, 10), k=i % 11)
        a = tuple(rng.choices(range(24), k=1+i % 25))
        assert verify.execute(a, xs) == dsl.run(a, xs) == dsl.run(symbolic.simplify(a), xs)
    assert symbolic.simplify((0, 1, 4)) == (1, 4)
    assert verify.execute([8], [1000000]) is None


def test_independent_rational_execution_and_denominators():
    au = mag._au()
    rng = random.Random(843)
    for i in range(150):
        t = mag._random_tree(rng, 1+2*(i % 16))
        a = mag.to_local(mag.from_tree(t))
        try:
            au.validate(t, 31)
        except ValueError:
            with pytest.raises(ValueError):
                verify.rational(a, Q(3), Q(1, 2))
        else:
            assert verify.rational(a, Q(3), Q(1, 2)) == au.value(t, Q(3), Q(1, 2))
    for bad in ((), (3, 4), (0, 1), (-1,), (2, 4, 5)):
        with pytest.raises(ValueError):
            verify.rational(bad, Q(1), Q(1))


def test_catalogue_proposals_must_pass_fresh_holdout():
    task = mag.make_tasks(21, 1)[0]
    proposals = symbolic.catalogue()[mag.prompt_text(task)]
    hit = next(a for a in proposals if verify.checker("mag", task)(a))
    assert verify.replay("mag", task, hit)
    task["holdout"][0][-2:] = ["0", "0"]
    assert not verify.replay("mag", task, hit)
    assert not verify.checker("mag", task)(hit)


def test_archive_retains_anchors_and_softens_failed_candidates():
    snapshot = {"rows": {"nnps": [["123", nnps.to_answer((1, nnps.END))]], "mag": []}}
    a = Archive(snapshot, capacity=1)
    bad, good = (1, nnps.END), (3, nnps.END)
    a.record("nnps", "123", good, [bad], "repair")
    a.record("nnps", "999", good, [], "net")
    a.consolidate()
    i = Index(a, "nnps")
    assert a.evictions == 1 and bad in i.answers
    assert i.nearest("123", True)[0] == good
    assert i.repair[bad] == [good]
    saved = json.loads(json.dumps(a.export()))
    assert Archive.restore(snapshot, saved).export() == a.export()


def test_macro_composition_grammar_and_induction():
    fragments = symbolic.mine("nnps", [(1, 4, 24), (1, 4, 7, 24)])
    assert (1, 4) in fragments
    assert (1, 4, 7, 24) in symbolic.compose("nnps", [(7, 24)], fragments, 6)
    for a in symbolic.compose("mag", [(0, 3, 4)], [(1, 4, 5)], 7):
        assert len(a) <= 7
        mag.to_tree(mag.to_answer(a))


def test_policy_worker_cannot_express_other_operations():
    code = policy.DEFAULT["nnps"]
    trace = {op: [1 if op == "net" else 0, 30] for op, _ in code}
    best = policy.isolated("nnps", [trace], 42, code)
    assert policy.replay(best, [trace], 13) < policy.replay(code, [trace], 13)
    for bad in (["import", 1], ["lookup", True], ["lookup", -1], ["lookup", 4097], ["net", 1]):
        with pytest.raises(ValueError):
            policy.validate([bad, *code[1:]], "nnps")


def test_inverse_preimages_and_noninvertible_prefix():
    for op, pre in inverse.predecessors((4, 16)):
        assert verify.execute([op], pre) == [4, 16]
    t = {"ins": [[1, -3, 5, 4, 2]], "outs": [[-5, -4]]}
    answers = islice(inverse.search(t, [(0, 14)], 5), 5000)
    assert any(a and verify.replay("nnps", t, a) for a in answers)


def test_extended_bounds_leave_original_grammar_unchanged():
    task = nnps.make_tasks(31, 1)[0]
    a = (*task["hidden"]["prog"], 24)
    long = (0, 0)*10 + a
    assert verify.checker("nnps", task, True)(long)
    assert not verify.checker("nnps", task)(long)
    t = (1, 3)*15 + (4,)
    obs = train.law_task(t, random.Random(4))
    assert verify.checker("mag", obs, True)(t) and verify.replay("mag", obs, t)
    assert not verify.checker("mag", obs)(t)
    assert mag.GRAMMAR.max_nodes == 9 and nnps.GRAMMAR.max_nodes == 6


def test_evolution_and_transfer_do_not_need_generator_labels():
    t = train.law_task((0, 4, 5), random.Random(42))
    a, history = discovery.evolve_law(t["train"], [(0, 4, 5)], 45)
    assert verify.replay("mag", t, a) and history[-1]["tested"] > 0
    tokens = discovery.translate((1, 4, 5))
    assert apedp.formula(tokens) == "(a * b)"
    with pytest.raises(ValueError):
        discovery.translate((2, 3, 5))
    assert discovery.rank_templates([tokens], [[1, 3], [3, 2], [4, 2]], [3, 6, 8]) == [tokens]


def test_charge_before_inference_and_checks():
    a = Archive({"rows": {"nnps": [], "mag": []}})
    net = Network(48, np.random.default_rng(42))
    model = Controller(a, net)
    t = mag.make_tasks(10, 1)[0]
    first_check = 206 + mag.VERIFY_TICKS                 # the controller's own charges, then the judge's price
    for budget in (1, 49, 50, 199, 205, 206, first_check - 0.5, first_check, 120000):
        r = model.solve("mag", t, budget)
        assert r.spent <= budget
        if budget < first_check:
            assert not r.checks and not r.answer and r.cost == budget+1
    assert r.answer


def test_one_seed_end_to_end_and_changed_evidence(tmp_path, monkeypatch):
    # Force only the fixture's parent. The research gate still runs normally.
    def force(self, last=False):
        self.status = "certified"
        return self.status

    root, data, refs, out = [tmp_path / s for s in ("source", "data", "refs", "out")]
    with monkeypatch.context() as m:
        m.setattr(cert.Test, "decide", force)
        parent = rsi.Run(root, scale="tiny", seed=3, backend="memory")
        parent.run(generations=1)
    cohort.prepare(root, data, 1, 1, 2, 2)
    assert all("hidden" not in t for part in ("train", "dev")
               for tasks in cohort.load(data / f"{part}-0.json").values() for t in tasks)
    keys = set()
    for part in ("train", "dev", "test", "gate"):
        for d, tasks in cohort.load(data / f"{part}-0.json").items():
            for task in tasks:
                key = rsi.DOMAINS[d].novel_key(task)
                assert key not in keys and key not in parent.used[d]
                keys.add(key)
    refs.mkdir()
    reference.score((root, data, refs, 0))
    cohort.dump(refs / "seals.json", {"reference-0.json": file_digest(refs / "reference-0.json")})
    run.init(root, data, refs, out, 1)
    assert run.work((root, data, refs, out, 0))[1] != "certified"
    assert run.work((root, data, refs, out, 0))[1] == "already evaluated"
    report = run.summarize(data, out)
    assert research_audit.audit(root, data, refs, out) == report["after_gate"]
    assert report["after_gate"]["controller"] == report["after_gate"]["baseline"]
    with pytest.raises(IntegrityError):
        run.selected(root, data, out, 0)
    evidence = out / "0/evidence.json"
    evidence.write_text("{}")
    with pytest.raises(IntegrityError):
        run.summarize(data, out)
