"""Research controls for the five-row program synthesis experiments."""
from pathlib import Path

import pytest

from axiom_loop.core import IntegrityError
from axiom_loop.discovery import landmarks, programs
from axiom_loop.research.cohort import load


def test_separated_inputs_and_teacher_information():
    _, task, extra, probes = next(landmarks.cases(1))
    seen = {tuple(x) for x in task["ins"] + task["hidden"]["gen_ins"]}
    new = [tuple(x) for batch in extra for x in batch["ins"]] + list(map(tuple, probes))
    assert len(set(new)) == 84 and not seen.intersection(new)
    visible = {k: task[k] for k in ("ins", "outs")}
    for arm in ("plain", "conflict"):
        assert landmarks.stages(visible, [], arm) == [(25, [visible])]
    assert landmarks.stages(visible, extra, "extra5") == [(25, [extra[0], visible])]
    for arm, lengths in (("middle", [12, 13]), ("five_parts", [5]*5)):
        steps = landmarks.stages(task, extra, arm)
        assert [length for length, _ in steps] == lengths
        parts = []
        offset = 0
        for length, (t,) in steps:
            assert set(t) == {"ins", "outs"}
            p = task["hidden"]["prog"][offset:offset+length]
            assert programs.checked(p, [t], length)
            parts.append(p)
            offset += length
        prediction = dict(parts=parts, work=[100]*len(steps))
        assert landmarks.score(prediction, steps, task, probes, 500)["strict"]
        with pytest.raises(IntegrityError, match="step count"):
            landmarks.score(dict(parts=parts, work=[501]), steps, task, probes, 500)


def test_native_pruning_preserves_valid_coalescence(tmp_path):
    exe = programs.build(tmp_path / "conflict", prune_conflicts=True)
    xs = [[3, 1], [1, 3], [3, 2], [2, 1], [4, 1]]
    ys = [sorted(x) for x in xs]
    t = dict(ins=xs, outs=ys)
    answer = landmarks.search((exe, [], [(5, [t])], 5000))
    assert programs.checked(answer["parts"][0], [t], 5)
    wrong = dict(ins=[xs[0]]*5, outs=ys)
    failed = landmarks.search((exe, [], [(5, [wrong])], 5000))
    assert failed["parts"] is None and len(failed["work"]) == 3
    assert max(failed["work"]) < 5000


def test_replay_rejects_bad_identity_and_labels():
    _, task, extra, probes = next(landmarks.cases(1))
    steps = landmarks.stages(task, extra, "plain")
    with pytest.raises(IntegrityError, match="identity"):
        landmarks.score(dict(parts=[[]], work=[]), steps, task, probes, 500)
    with pytest.raises(IntegrityError, match="incorrect part"):
        landmarks.score(dict(parts=[[99]], work=[1]), steps, task, probes, 500)


def test_published_landmarks():
    path = Path(__file__).resolve().parents[1] / "runs/discovery/landmarks.json"
    summary = landmarks.audit(path)
    report = load(path)
    for arm, result in summary.items():
        assert result["strict"] <= result["original"] <= result["matched"]
        assert result["strict"] == summary["plain"]["strict"] + result["wins"] - result["losses"]
        assert result["work"] <= 3 * report["budget_per_mode"] * len(report["rows"])
    with pytest.raises(ValueError):
        landmarks.study(path)
