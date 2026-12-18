"""The loop end to end at toy size, and the guards that keep it from grading itself."""
import pytest

from axiom_loop.core import IntegrityError, Ledger
from axiom_loop.loop import Run


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    r = Run(tmp_path_factory.mktemp("run"), scale="tiny", steps=40)
    r.history = r.run(1)
    return r


def test_one_iteration_records_everything(run):
    kinds = [rec["kind"] for rec in Ledger(run.dir / "ledger.jsonl").records()]
    assert kinds[:4] == ["pins", "operator_card", "holdouts", "baseline"]
    assert {"select", "collect", "model", "train", "gate", "done"} <= set(kinds)
    g = run.history[0]
    assert set(g["candidate"]) == {"nnps", "mag", "apedp"}
    for name, rows in run.data.items():
        dom = run.domains[name].module
        assert all(isinstance(e["answer"], list) for e in rows.values())


def test_tampered_verifier_stops_the_loop(run):
    pin = run.pins["nnps"]
    bad = type(pin)(pin.name, pin.root, pin.commit, ((pin.files[0][0], "0" * 64), *pin.files[1:]))
    run.pins["nnps"] = bad
    try:
        with pytest.raises(IntegrityError):
            run.check()
    finally:
        run.pins["nnps"] = pin


def test_holdout_tasks_cannot_enter_training(run, monkeypatch):
    for name in ("nnps", "mag", "apedp"):
        held = list(run.holdouts[name].tasks)
        monkeypatch.setattr(run.domains[name].module, "make_tasks", lambda seed, n, held=held, **k: held)
    before = {n: dict(v) for n, v in run.data.items()}
    report = run.collect(None, None, 99)       # nothing left to solve, so no worker pool is needed
    for name in ("nnps", "mag", "apedp"):
        assert report[name]["n"] == 0 and report[name]["dropped_holdout_overlaps"] == len(run.holdouts[name].tasks)
        assert run.data[name] == before[name]
        assert not run.holdouts[name].keys & set(run.data[name])


def test_edited_ledger_stops_the_loop(run):
    path = run.dir / "ledger.jsonl"
    text = path.read_text()
    try:
        assert '"kind": "done"' in text
        path.write_text(text.replace('"kind": "done"', '"kind": "dome"'))
        with pytest.raises(IntegrityError):
            run.check()
    finally:
        path.write_text(text)
