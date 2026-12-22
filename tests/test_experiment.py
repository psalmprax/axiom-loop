import json

import pytest

from axiom_loop import experiment, rsi


def test_no_overwriting_plan_or_scoring_failed_run(tmp_path):
    plan = {"seeds": [1], "arms": ["self"], "budget": {}, "minutes": 1}
    (tmp_path / "preregistration.json").write_text(json.dumps(plan))
    with pytest.raises(FileExistsError):
        experiment.launch(tmp_path, ["self"], [1], 1)
    with pytest.raises(ValueError, match="did not finish"):
        experiment.final(tmp_path, 1)


def test_tiny_memory_final_report(tmp_path, monkeypatch):
    run = rsi.Run(tmp_path / "self-s1", backend="memory", scale="tiny", seed=1)
    run.run(generations=1)
    plan = {"seeds": [1], "arms": ["self"], "budget": run.budget,
            "minutes": 1, "backends": {"self": "memory"}}
    path = tmp_path / "preregistration.json"
    path.write_text(json.dumps(plan))
    monkeypatch.setattr(experiment, "tune_blind", lambda *_: rsi.default_rules())
    results = experiment.final(tmp_path, 2)["seeds"]["1"]
    for d in rsi.DOMAINS:
        assert results["audit"]["self"][d]["correct"] <= results["solved"]["self"][d] <= 2
        novelty = results["self_solved_by_prompt_novelty"][d]
        assert sum(pair[1] for pair in novelty.values()) == 2
    assert len(results["tasks_sha256"]) == 64
    for other, row in results["paired_self_vs"].items():
        assert type(row["ticks_comparable"]) is bool and 0 < row["p_wall_lower"] <= 1
        rates = sorted(results["solved"][n]["ticks_per_microsecond"] for n in ("self", other))
        assert row["ticks_comparable"] == (rates[1] <= experiment.TICK_SPREAD * rates[0])
        assert abs(row["wall_seconds_saved"]
                   - (results["solved"][other]["real_s"] - results["solved"]["self"]["real_s"])) < 1e-9
    plan["backends"]["self"] = "neox"
    path.write_text(json.dumps(plan))
    with pytest.raises(ValueError, match="does not match"):
        experiment.final(tmp_path, 2)
