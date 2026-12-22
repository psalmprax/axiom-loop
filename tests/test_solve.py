import pytest

from axiom_loop import rsi, solve
from axiom_loop.domains import maggrav


def test_read_only_inference_and_computed_features(tmp_path):
    run = rsi.Run(tmp_path, backend="memory")
    before = run.ledger.path.read_bytes()
    result = solve.solve(tmp_path, "nnps", {"ins": [[2, 1, 3], [0, -1, 4]],
                                           "outs": [[3, 1, 2], [4, -1, 0]],
                                           "feat": [0], "hidden": {"prog": [1]}})
    assert result["solved"] and result["answer"] == "rev"
    assert result["scorer"] == "uniform" and run.ledger.path.read_bytes() == before


def test_exact_measurement_grid_uses_both_splits(tmp_path):
    rsi.Run(tmp_path, backend="memory")
    task = {name: [[str(r), str(r)] for r, s in grid]
            for name, grid in (("train", maggrav.TRAIN_RS), ("holdout", maggrav.HOLD_RS))}
    result = solve.solve(tmp_path, "mag", task)
    assert result["solved"] and result["answer"] == "'r'"
    task["holdout"][0] = ["8", "8"]
    assert not solve.context("mag", task).verify(maggrav.to_local(maggrav.from_tree("r")))


@pytest.mark.parametrize("domain,task", [
    ("nnps", {"ins": [], "outs": []}),
    ("nnps", {"ins": [[1]], "outs": [[1], [1]]}),
    ("nnps", {"ins": [[True]], "outs": [[1]]}),
    ("mag", {"train": [], "holdout": []}),
    ("mag", {"train": [["2", "1"]] * 9}),
])
def test_bad_input_rejected(domain, task):
    with pytest.raises(ValueError):
        solve.context(domain, task)
