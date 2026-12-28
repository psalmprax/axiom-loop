"""The batched interpreter, search and training stages of the trained-ranker study. Skipped where PyTorch is missing."""
import random

import pytest

torch = pytest.importorskip("torch")

from axiom_loop.domains import nnps  # noqa: E402
from axiom_loop.investigation import ranker as rk  # noqa: E402

CPU = torch.device("cpu")


@pytest.fixture(scope="module")
def ends():
    return rk.Endings(CPU)


def rows(x, n):
    return [[r[:k] for r, k in zip(a, b)] for a, b in zip(x.tolist(), n.tolist())]


def test_batched_operations_match_the_project_interpreter():
    dsl, _ = nnps._import()
    rng = random.Random(4)
    lists = [[rng.choice((rng.randint(-9, 9), rng.randint(-5, 5), rng.randint(-40000, 40000))) for _ in range(rng.randint(0, 9))] for _ in range(1500)]
    x, n = rk.to_tensors([lists[i:i + 5] for i in range(0, 1500, 5)], CPU)
    for k in range(rk.OPS):
        a, b, ok = rk.prim(k, x, n)
        got = [r for item in rows(a, b) for r in item]
        for want, have, fine in zip((dsl.run([k], v) for v in lists), got, ok.flatten().tolist()):
            assert fine == (want is not None) and (want is None or want == have), k


def test_reversible_steps_come_back():
    g = torch.Generator().manual_seed(3)
    start = rk.inputs((400, 5), g, CPU)
    for k in rk.UNDO:
        x, n, _ = rk.prim(k, *start)
        a, b, ok = rk.back(k, x, n)
        c, d, _ = rk.prim(k, a, b)
        assert ok.all() and (c[ok] == x[ok]).all() and (d[ok] == n[ok]).all(), k


def test_drawn_tasks_follow_the_project_rules():
    dsl, _ = nnps._import()
    prog, xs, ns = rk.draw(40, torch.Generator().manual_seed(5), CPU)
    for p, ins, outs in zip(prog.tolist(), rows(xs[:, 0], ns[:, 0]), rows(xs[:, -1], ns[:, -1])):
        assert [dsl.run(p, v) for v in ins] == outs and nnps.nondegenerate(ins, outs)


def test_every_answer_replays_and_keeping_the_source_helps(ends):
    dsl, _ = nnps._import()
    prog, xs, ns = rk.draw(6, torch.Generator().manual_seed(6), CPU)
    tasks = [{"ins": a, "outs": b, "hidden": {"prog": p}} for p, a, b in zip(prog.tolist(), rows(xs[:, 0], ns[:, 0]), rows(xs[:, -1], ns[:, -1]))]
    plain, _ = rk.solve(tasks, "hand", None, 40, CPU, ends)
    kept, _ = rk.solve(tasks, "hand", None, 40, CPU, ends, keep=True)
    for t, a, b in zip(tasks, plain, kept):
        for p in a["answers"] + b["answers"]:
            assert len(p) <= rk.LEN and [dsl.run(p, v) for v in t["ins"]] == t["outs"]
        assert b["held"] >= a["held"]
    assert all(r["answers"] for r in kept)


def test_order_of_examples_does_not_change_the_score():
    torch.manual_seed(1)
    net = rk.Ranker(16)
    _, xs, ns = rk.draw(8, torch.Generator().manual_seed(7), CPU)
    x, n, gx, gn = xs[:, 9], ns[:, 9], xs[:, -1], ns[:, -1]
    d, q = torch.full((8,), 9), torch.tensor([3, 0, 4, 1, 2])
    a, b = net(*rk.encode(x, n, gx, gn, d)), net(*rk.encode(x[:, q], n[:, q], gx[:, q], gn[:, q], d))
    assert rk.encode(x, n, gx, gn, d)[0].shape == (8, 5, rk.FE) and torch.allclose(a, b, atol=1e-5)


def test_all_three_stages_and_the_chooser_run(ends, tmp_path):
    # A wall-clock assertion changed outcomes when another process competed
    # for CPU. Exercise the same training operations on a fixed turn budget.
    from axiom_loop.investigation.ranker_resume import train
    report = train(tmp_path, [1], 2, 2, 2, h=8, tasks=2, width=12,
                   chooser_tasks=4, chooser_width=24)
    for stage in ("pre", "post", "rl"):
        state = torch.load(tmp_path / f"{stage}-1.pt", weights_only=True)
        assert report[f"{stage}-1"]["programs"] > 0
        assert all(p.isfinite().all() for p in state.values())
    assert report["rl-1"]["rl"]["groups"] > 0
    assert report["rl-1"]["rl"]["fits"] >= report["rl-1"]["rl"]["wrong"]
    assert report["chooser"]["groups"] > 0
    pre = torch.load(tmp_path / "pre-1.pt", weights_only=True)
    for stage in ("post", "rl"):
        child = torch.load(tmp_path / f"{stage}-1.pt", weights_only=True)
        assert any(not torch.equal(pre[k], child[k]) for k in pre), stage


def test_a_restart_keeps_finished_parts(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(rk, "phase", lambda net, stage, *a, **k: calls.append(stage) or {"stage": stage})
    monkeypatch.setattr(rk, "train_chooser", lambda *a: (rk.Chooser(), {}))
    for _ in range(2):
        rk.train(tmp_path, [1, 2], 1, 1, 1, CPU, h=8, say=lambda *a, **k: None)
    assert calls == ["pre", "post", "rl"] * 2


def test_an_interrupted_trial_continues_where_it_stopped(tmp_path, monkeypatch):
    from axiom_loop.investigation import ranker_trial as rt

    monkeypatch.setattr(rt, "WIDTH", 12)
    monkeypatch.setattr(rt, "LARGE", 24)
    monkeypatch.setattr(rk, "pick_device", lambda: CPU)
    torch.manual_seed(1)
    for stage in ("pre", "post", "rl"):
        torch.save(rk.Ranker(8).state_dict(), tmp_path / f"{stage}-1.pt")
    torch.save(rk.Chooser().state_dict(), tmp_path / "chooser.pt")
    real, done = rk.solve, []

    def stops(tasks, kind, *a, **k):
        if len(done) == 3:
            raise KeyboardInterrupt
        done.append(kind)
        return real(tasks, kind, *a, **k)

    quiet = lambda *a, **k: None  # noqa: E731
    monkeypatch.setattr(rk, "solve", stops)
    with pytest.raises(KeyboardInterrupt):
        rt.run(tmp_path, [1], 2, practice=True, say=quiet)
    again = []
    monkeypatch.setattr(rk, "solve", lambda tasks, kind, *a, **k: again.append(kind) or real(tasks, kind, *a, **k))
    rt.run(tmp_path, [1], 2, practice=True, say=quiet)
    assert len(again) == 3 and rt.audit(tmp_path / "practice.json")
    with pytest.raises(ValueError, match="has been run"):
        rt.run(tmp_path, [1], 2, practice=True, say=quiet)


def test_the_recorded_decisions_follow_from_the_verdicts():
    import json
    from pathlib import Path

    from axiom_loop.investigation import ranker_trial as rt

    data = json.loads((Path(__file__).parents[1] / "runs/investigation/ranker-gpu.json").read_text())
    solved = {k: [int(i in set(v)) for i in range(600)] for k, v in data["solved"].items()}
    for place, seeds in (("colab", (1, 2, 3)), ("kaggle", (4, 5, 6))):
        arms = {k: {"first": v, "chosen": v, "fits": 0, "held": [0], "seconds": 0} for k, v in solved.items()}
        got, saved = rt.summary(arms, seeds, 600), data[place]["summary"]
        assert not got["keep_training"] and not got["keep_rl"] and got["seeds_where_rl_is_ahead"] == saved["seeds_where_rl_is_ahead"]
        for q in ("training", "reward"):
            assert got[q]["gain"] == pytest.approx(saved[q]["gain"]) and got[q]["p"] == pytest.approx(saved[q]["p"])
