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
    # Lineage 2: every kind of search, blind ones included, is charged close to one tick per microsecond.
    assert {"blind", "always", "root", "bag"} <= set(rates) and all(0.7 < v < 1.4 for v in rates.values())
    assert mine[-1]["comparable"] is True and mine[-1]["spread"] <= calibrate.SPREAD
    assert mine[-1]["reuse"] == {"exact": True, "rewind": True}         # the prices describe an engine that can roll back


def test_the_earlier_lineage_charged_blind_search_several_times_too_much():
    old = json.loads((RECORDS / "engine-f0d6584.json").read_text())
    assert old["kinds"]["blind"]["ticks_per_microsecond"] > 3 and old["comparable"] is False
