"""The calibration report must stay usable, and the engine in the tree must have a recorded rate."""
import json
from pathlib import Path

import pytest

from axiom_loop import engine
from axiom_loop.core import file_digest
from scripts import calibrate

RECORDS = Path(__file__).resolve().parents[1] / "runs" / "calibration"


def test_calibration_reports_every_kind_with_nonnegative_costs():
    report = calibrate.calibrate(tasks=1, rounds=1, repeats=1)
    assert set(report["kinds"]) == {"blind", "always", "root", "bag"}
    for kind in report["kinds"].values():
        assert kind["runs"] > 0 and kind["wall_s"] > 0 and kind["charged_s"] > 0
    for fitted in report["fit"].values():
        assert all(v >= 0 for v in fitted["microseconds"].values())
    assert report["charged"]["expand"] == engine.TICKS["expand"] + engine.TICKS["pop"]
    assert type(report["comparable"]) is bool and report["spread"] >= 1
    with pytest.raises(ValueError):
        calibrate.calibrate(tasks=0)


def test_the_engine_in_the_tree_has_a_recorded_calibration():
    current = file_digest(Path(engine.__file__))
    reports = [json.loads(p.read_text()) for p in sorted(RECORDS.glob("*.json"))]
    mine = [r for r in reports if r["engine"] == current]
    assert mine, "engine.py changed: run python -m scripts.calibrate --out runs/calibration/NAME.json"
    rates = {k: v["ticks_per_microsecond"] for k, v in mine[-1]["kinds"].items()}
    # The documented state of this engine: blind search is over-charged, the rest is close to one.
    assert rates["blind"] > 3 and all(0.7 < v < 1.4 for k, v in rates.items() if k != "blind")
    assert mine[-1]["comparable"] is False
