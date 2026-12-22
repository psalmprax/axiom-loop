"""Controls for the isolated R1–R32 studies."""

from pathlib import Path

import pytest
import torch

from axiom_loop.core import IntegrityError
from axiom_loop.discovery import programs
from axiom_loop.investigation import interventions, recall, safeguards, subgoals
from axiom_loop.research.cohort import load

REPORTS = Path(__file__).resolve().parents[1] / "runs" / "investigation"


def test_replay_all_seven_treatments():
    data = subgoals.audit(REPORTS / "subgoals.json")
    assert set(data["totals"]) == set(subgoals.ARMS)


def test_plan_has_no_teacher_dependency():
    train, held = subgoals.draw(8, 1)
    models = subgoals.fit(train)
    task = held[0]
    visible = {k: task[k] for k in ("ins", "outs")}
    for arm in subgoals.ARMS:
        assert subgoals.plan(task, models, arm) == subgoals.plan(visible, models, arm)
    with pytest.raises(ValueError):
        subgoals.plan(visible, models, "oracle")


def test_search_control_and_input_validation(tmp_path):
    xs = [[3, 1], [1, 3], [3, 2], [2, 1], [4, 1]]
    examples = [{"ins": xs, "outs": [sorted(x) for x in xs]}]
    control = programs.build(tmp_path / "original")
    study = programs.build(tmp_path / "study", research=True)
    guide = subgoals.plan(examples[0], {}, "plain")[1]
    result = programs.search(control, examples, [], 5, 5000)
    assert result[0] and result == programs.search(study, examples, [], 5, 5000, guidance=guide)
    with pytest.raises(ValueError):
        programs.search(study, examples, [], guidance=guide[:-1])
    with pytest.raises(ValueError):
        programs.search(study, examples, [], order=list(range(24)), guidance=guide)


def test_query_and_symbolic_replay():
    report = load(REPORTS / "interventions.json")
    for name in ("queries", "expanded"):
        spec = report[name]
        q = interventions.queries(spec["seed"], spec["pairs"], spec["depth"])
        assert {k: v for k, v in q.items() if k != "seconds"} == {
            k: v for k, v in spec.items() if k != "seconds"
        }
    assert interventions.compress() == report["compression"]


def test_replay_and_corrupted_writes():
    torch.manual_seed(619)
    mem = recall.Memory().eval().requires_grad_(False)
    q, v = torch.randn(2, 2, recall.D).unbind(0)
    w = torch.zeros(2, recall.H, recall.D)
    basis = safeguards.span(mem.address(v[:, None]))
    better = mem.write(w, q, v, "learned", basis)
    assert safeguards.check_edit(mem, w, q, v, basis, better) < 2e-5
    assert torch.allclose(mem.read(better, v[:, None]), mem.read(w, v[:, None]), atol=2e-5)
    for fake in (w, better[:1], better + torch.nan, better + 0.1):
        with pytest.raises(IntegrityError):
            safeguards.check_edit(mem, w, q, v, basis, fake)


def test_stream_and_frozen_native_path():
    net = recall.model.build(32561, hidden_size=recall.D, intermediate_size=128, num_hidden_layers=1)
    mem = recall.Memory()
    keys = recall.encode(net, "nnps")
    with pytest.raises(ValueError):
        recall.stream(torch.Generator(), 2, 3, keys[:5], 4)
    recall.train(mem, net, keys[:47], 3)
    snapshot = net.gpt_neox.embed_in.weight.clone()
    row, sample = recall.trial(mem, net, keys[47:], recall.vocab.NNPS_IDS, 12, 4, 3)
    assert row["exact"] == row["n"] == 12
    assert recall.native_check(net, sample)["vectors"] == 4
    assert torch.equal(net.gpt_neox.embed_in.weight, snapshot)
    study = safeguards.probe(mem, net, keys[47:], seed=712, batch=3, n=4)
    for project in ("mag", "apedp"):
        record = study["cross_domain"][project]
        assert record["absent"] == 12
        assert all(0 <= count <= 12 for count in record.values())
