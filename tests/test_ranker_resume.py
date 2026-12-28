"""Actual ranker/chooser training turns, including optimizer and task-pool replay."""
import pytest
import torch

from axiom_loop.investigation import ranker_resume as resume

ARGS = dict(seeds=[1], pre_turns=2, post_turns=2, chooser_turns=2, h=8,
            tasks=2, width=12, chooser_tasks=4, chooser_width=24)


def equal(a, b):
    if isinstance(a, torch.Tensor):
        return isinstance(b, torch.Tensor) and torch.equal(a, b)
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, (tuple,list)):
        return len(a) == len(b) and all(equal(x, y) for x,y in zip(a,b))
    return a == b


def test_ranker_study_exact_resume(tmp_path):
    full, part = tmp_path / "full", tmp_path / "part"
    want = resume.train(full, **ARGS)
    # Interrupt inside pre-training, then reinforcement, then chooser.
    for i, count in enumerate([1, 4, 2]):
        with pytest.raises(resume.RankerPaused):
            resume.train(part, resume=bool(i), stop_after=count, **ARGS)
        torch.manual_seed(900 + i)
    got = resume.train(part, resume=True, **ARGS)
    assert got == want
    for name in ("pre-1", "post-1", "rl-1", "chooser"):
        assert equal(resume._read(full / (name + ".ckpt")), resume._read(part / (name + ".ckpt")))
        assert equal(torch.load(full / (name + ".pt"), weights_only=True),
                     torch.load(part / (name + ".pt"), weights_only=True))
    assert want["rl-1"]["rl"]["groups"] > 0
    assert want["pre-1"]["programs"] == 4
    assert want["chooser"]["groups"] > 0


def test_ranker_resume_identity_and_corruption(tmp_path):
    with pytest.raises(resume.RankerPaused):
        resume.train(tmp_path, stop_after=1, **ARGS)
    with pytest.raises(ValueError, match="resume"):
        resume.train(tmp_path, **ARGS)
    with pytest.raises(ValueError, match="identity"):
        resume.train(tmp_path, resume=True, **(ARGS | {"width": 13}))
    p = tmp_path / "pre-1.ckpt"
    raw = p.read_bytes()
    p.write_bytes(raw[:-1])
    with pytest.raises(ValueError, match="checksum"):
        resume.train(tmp_path, resume=True, **ARGS)
    p.write_bytes(raw)
    saved = resume._read(p)
    saved["done"] = 99
    resume._save(p,saved)
    with pytest.raises(ValueError, match="cursor"):
        resume.train(tmp_path, resume=True, **ARGS)
