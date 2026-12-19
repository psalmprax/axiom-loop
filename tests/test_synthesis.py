"""Contracts for recursive synthesis, including source separation and replay."""
import gzip
import json
import random

import numpy as np
import pytest

from axiom_loop.core import IntegrityError
from axiom_loop.domains import apedp, maggrav as mag, nnps
from axiom_loop.research import train, verify
from axiom_loop.synthesis import audit, branch, challenge, distill, evolve, operators, scale, short, transfer


@pytest.fixture(scope="module")
def batch(tmp_path_factory):
    return short.build(tmp_path_factory.mktemp("synth") / "batch")


def test_prefix_cache_and_fallback(batch):
    rng = random.Random(448)
    tasks = [nnps.dream((4, 3, 0, nnps.END), rng) for _ in range(10)]
    assert all(tasks)
    rows = list(short.predict(batch, [(4, 3, 1), (4, 3, 0)], tasks, False))
    for t, (a, work, rank) in zip(tasks, rows, strict=True):
        assert verify.replay("nnps", t, a) and rank == 2 and work > 0
    assert list(short.predict(batch, [], [tasks[0]], False))[0][0] is None
    assert list(short.predict(batch, [], [tasks[0]]))[0][0] is not None
    with pytest.raises(ValueError):
        list(short.predict(batch, [(99,)], [tasks[0]]))


def test_population_budget_and_independent_check(tmp_path):
    exe = challenge.build(tmp_path / "population")
    task = {"ins": [[1, -2, 3]]*5, "outs": [[3, -2, 1]]*5}
    answer, counts = challenge.population(exe, task, [(0, 0)], 55, 2)
    assert answer and verify.replay("nnps", task, answer)
    assert 0 < counts["attempts"] <= 7200
    with pytest.raises(ValueError):
        challenge.population(exe, task, [], 2, 200)


def test_compositions_expand_and_do_not_reference_future():
    data = {(1, 2, 3, 1, 2): 44, (1, 2, 3): 20}
    codes = evolve.induce(data, [], 4)
    assert any(max(pair) >= 24 for pair in codes)
    for p in data:
        assert evolve.expand(codes, evolve.encode(codes, p)) == p
    with pytest.raises(ValueError):
        evolve.expand([(24, 0)], [24])


def test_conditional_synthesis_and_depth():
    rows = [([0]*15, (0,))]*150 + [([1]*15, (1,))]*150
    program = branch.deepen(branch.leaf(rows, 1)[0], rows, 1)
    assert branch.route(program, [0]*15) == [[0]]
    assert branch.route(program, [1]*15) == [[1]]
    program["yes"] = program
    with pytest.raises(ValueError):
        branch.route(program, [0]*15)


def test_synthetic_prior_is_reproducible():
    p, keys = distill.demonstrate((1313, 32))
    assert len(set(keys)) == 32 and (p, keys) == distill.demonstrate((1313, 32))
    main, tail = distill.priority({(0,): 1, (0, 0, 0): 2, (1,): 1}, [[1, 3, -4]])
    assert main == [(0, 0, 0), (1,)] and tail == [(0,)]


def test_exact_signature_and_alias_rejection():
    a = (0, 5, 2, 3, 0, 3, 0, 5, 5)
    t = train.law_task(a, random.Random(42))
    hit = scale.propose(t["train"])
    assert hit and hit != a
    assert not verify.replay("mag", t, hit)
    assert not mag.verify(t, mag.to_answer(hit))
    assert verify.replay("mag", t, a)


def test_exact_composed_inverse_certificate():
    code = [(0, (4,)), (3, (3,)), (1, (4, )), (2, (4,))]
    assert operators.certify(code)
    t = operators.splice(code, (4,))
    mag._au().validate(mag.to_tree(mag.to_answer(t)), 31)
    assert len(operators.constants(9)) == 13
    with pytest.raises(ValueError):
        operators.constants(14)
    with pytest.raises(ValueError):
        operators.invert([], width=0)


def test_identical_measurements_and_sealed_receipts(tmp_path):
    folder = tmp_path / "campaign"
    folder.mkdir()
    plan = {"seed": 77, "domain": "mag", "size": 6, "shards": 1}
    args = folder, plan, 0, None, None
    scale.shard(args)
    s = scale.summarize(folder, plan, set())
    assert s["totals"]["correct"] == 6
    assert audit.replay((folder, s["receipts"][0], "mag", 6)) == 6
    with gzip.open(folder / "0.jsonl.gz", "rt") as log:
        repeated = json.loads(next(log))[0]
    with pytest.raises(IntegrityError):
        scale.summarize(folder, plan, {repeated})
    (folder / "0.jsonl.gz").write_bytes(b"edited")
    with pytest.raises(IntegrityError):
        scale.shard(args)


def test_paired_statistics_reject_misaligned_rows(tmp_path):
    for name in ("left", "right"):
        folder = tmp_path / name
        folder.mkdir()
        with gzip.open(folder / "0.jsonl.gz", "wt") as f:
            f.write(json.dumps([name, [0], True, 1]))
    with pytest.raises(IntegrityError):
        audit.paired(tmp_path / "left", tmp_path / "right", 1)


def test_fitted_signed_shift():
    ids = {x: i for i, x in apedp.SYM.items()}
    tokens = [ids[x] for x in ("cos", "+", "a", "c")]
    X = np.random.default_rng(42).uniform(1, 5, (200, 2))
    y = np.cos(X[:, 0]-.73)
    expr = transfer.calibrated(tokens, X, y)
    assert np.allclose(apedp._values(apedp._law_fn(expr), X), y, atol=.001)


def test_published_long_draws_and_context_tampering():
    from pathlib import Path
    from axiom_loop.synthesis import recheck

    folder = Path(__file__).resolve().parents[1] / "runs" / "synthesis"
    for filename, count in (("long.json", 4), ("long2.json", 9)):
        data = json.loads((folder / filename).read_text())
        assert recheck.recheck(data) == count
        row = next(r for r in data["domains"]["mag"]["rows"] if r["recovered"])
        row["operator"][0][1].append(3)
        with pytest.raises(IntegrityError, match="operand"):
            recheck.check_operator(row["answer"], row["operator"])
