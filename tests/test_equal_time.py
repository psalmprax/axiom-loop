"""Equal-time scoring of an experiment's systems, and the cross-project transfer experiment."""
import json

from axiom_loop import equal_time, experiment, rsi, transfer


def test_equal_time_scoring_of_a_tiny_run(tmp_path, monkeypatch):
    run = rsi.Run(tmp_path / "self-s2", scale="tiny", seed=2)
    run.run(generations=1)
    plan = {"seeds": [2], "arms": ["self"], "budget": run.budget, "minutes": 60}
    (tmp_path / "preregistration.json").write_text(json.dumps(plan))
    monkeypatch.setattr(experiment, "tune_blind", lambda *_: rsi.default_rules())
    out = tmp_path / "equal-time"
    report = equal_time.evaluate(tmp_path, out, n_test=2, n_calibration=1)
    row = report["seeds"]["2"]
    registered = json.loads((out / "preregistration-s2.json").read_text())
    assert registered["seed"] == 2 and registered["tests_per_project"] == 2
    assert set(registered["systems"]) | {equal_time.TIGHT} == set(row["solved"])
    assert {"blind", "blind-tuned", equal_time.TIGHT} <= set(row["solved"])
    for name, by in row["solved"].items():
        assert all(0 <= by[dom] <= 2 for dom in rsi.DOMAINS), name
    for name, by in row["seconds_per_task"].items():
        assert all(by[dom]["mean"] > 0 for dom in rsi.DOMAINS), name
    if "self" in row["solved"]:                                 # the run certified a model within its generation
        assert {"self+reuse", "model at every step", "model at every step+reuse"} <= set(row["solved"])
        assert row["reuse"]["exact"] is True
        pair = row["paired"][f"self vs {equal_time.TIGHT}"]
        assert 0 < pair["p_two_sided"] <= 1 and pair["solved"][0] == sum(row["solved"]["self"].values())
    assert report["total_solved"]["blind"] == row["solved"]["blind"]
    assert json.loads((out / "results.json").read_text())["question"] == equal_time.QUESTION


def test_fresh_tasks_never_repeat_and_stopwatch_scoring_stops():
    mod = rsi.DOMAINS["nnps"]
    used = set()
    first = equal_time.fresh_tasks(mod, used, 5, "a", 1)
    second = equal_time.fresh_tasks(mod, used, 5, "a", 1)
    keys = [mod.novel_key(t) for t in first + second]
    assert len(set(keys)) == 10 and set(keys) == used
    system = {"weights": None, "rules": rsi.default_rules()}
    ok, seconds, cap = equal_time.timed(system, rsi.UNIFORM, "nnps", first[0], 0.002, 500.0, ceiling=4000.0)
    assert seconds > 0 and cap <= 4000.0 and type(ok) is bool
    assert equal_time._two_sided(0, 0) == 1.0 and equal_time._two_sided(10, 0) < 0.01


def test_transfer_experiment_runs_end_to_end_at_toy_size(tmp_path):
    out = tmp_path / "transfer"
    report = transfer.run(out, examples=24, steps=3, seed=1, scale="tiny", batch_size=3, max_batches=2)
    def strict(constant):
        raise AssertionError(f"{constant} is not JSON")
    plan = json.loads((out / "preregistration.json").read_text(), parse_constant=strict)
    json.loads((out / "results.json").read_text(), parse_constant=strict)
    assert plan["final_training_loss"]["untrained"] is None             # it saw no data
    assert plan["batch"] == 3 and plan["training_steps"] == 3 and len(plan["tests"]) == len(transfer.TESTS)
    assert [t["test"] for t in report["tests"]] == [name for name, *_ in transfer.TESTS]
    alphas = [t["alpha"] for t in report["tests"]]
    assert abs(sum(alphas) - 0.05 * (1 - 1 / (len(alphas) + 1))) < 1e-12        # one shared error budget
    for row in report["tests"]:
        assert row["status"] in ("certified", "vetoed", "futile", "exhausted") and 3 <= row["pairs"] <= 6
        assert set(row["solved"]) == {row["candidate"], row["baseline"]}
    assert report["reuse_exact"] is True and len(report["plan_sha256"]) == 64
    assert sorted(p.name for p in (out / "models").iterdir()) == ["both", "mag-grav-only", "programs-only", "untrained"]
    # The baseline of the transfer and control tests knows nothing and is charged like a model.
    assert [t["baseline"] for t in report["tests"][:4]] == [transfer.UNIFORM] * 4
    guide = transfer.UniformGuide(1.0)
    assert guide.is_model and list(guide.dist([1, 2], [5, 6, 7, 8])) == [0.25] * 4
    control = transfer.uniform_control(out)
    assert json.loads((out / "uniform_control.json").read_text()) == control and "after the run" in control["note"]
    assert [row["test"] for row in control["tests"]] == [name for name, *_ in transfer.TESTS]
    assert all(0 <= row["solved_by_the_uniform_guide"] <= row["tasks"] for row in control["tests"])
    for row, recorded in zip(control["tests"], report["tests"]):          # the same tasks, so the same count
        if recorded["baseline"] == transfer.UNIFORM:
            assert row["solved_by_the_uniform_guide"] == recorded["solved"][transfer.UNIFORM]
