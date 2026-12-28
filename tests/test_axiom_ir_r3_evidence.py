"""Integrity checks on frozen data. No claim to rerun or authenticate the simulator."""

import hashlib
import json
from pathlib import Path

from axiom_loop.research.omega_whole_admission import normalize_receipt

ROOT = Path(__file__).resolve().parents[1] / "docs/evidence/axiom-ir-r3"


def load(name):
    return json.loads((ROOT / f"{name}.json").read_bytes())


def test_complete_candidate_scope_and_matched_replays():
    change = load("cancellation")
    scan = load("candidate-scan")
    windows = load("windows-summary")
    raw = (ROOT / "proof.tsv").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == change["proof_sha256"]
        == windows["proof_sha256"]
    )
    indices = [tuple(map(int, row.split())) for row in raw.splitlines()]
    assert all(op == 33 and 0 <= t < change["source_operations"] for t, op in indices)
    assert sorted(set(indices)) == indices
    assert len(indices) == change["pair_count"] * 2 == change["saved"]
    assert change["source_operations"] - len(indices) == scan["instructions"]
    assert scan["instructions"] == change["candidate_operations"]
    assert change["candidate_sha256"] == windows["source_sha256"]
    assert scan["peak_scratch"] == windows["outside"]["peak"] == 60
    assert all(
        row["projection"]["projected"]["peak"] == 60 for row in windows["windows"]
    )
    assert len(windows["windows"]) == 5
    assert all(len(row["choices"]) == 4 for row in windows["windows"])
    for row in windows["windows"]:
        for opt in row["choices"]:
            assert opt["proof"]["phase_preserved"] is True
            assert opt["source_coordinate_profile"]["peak"] == 60

    pairs = load("matched-batches")
    salts = set()
    for salt in "AB":
        receipt = load(f"receipt-{salt}")
        norm = normalize_receipt(receipt)
        assert norm["scope"] == "simulator_core" and norm["verified"] == 102400
        assert norm["width"] == scan["total_width"] == 900
        assert norm["circuit"] == change["candidate_sha256"]
        assert receipt["leaderboard_verified"] is False
        assert receipt["reaction_depth"] is None
        assert receipt["num_ops"] == scan["instructions"]
        salts.add(norm["salt"])
        rows = [r for r in pairs if r["candidate_identity"]["salt"] == norm["salt"]]
        assert len({r["matched_task"][0] for r in rows}) == len(rows)
        assert sum(r["candidate_result"][0] for r in rows) == receipt["value_errors"]
        assert sum(r["candidate_result"][1] for r in rows) == receipt["phase_errors"]
        for r in rows:
            assert all(receipt[k] == v for k, v in r["candidate_identity"].items())
            assert r["baseline_sha256"] == change["source_sha256"]
            a, b = r["baseline_result"], r["candidate_result"]
            assert a[:3] == b[:3]
            counts = dict(a[3])
            counts["CX"] -= change["saved"] * norm["batch"]
            assert counts == b[3]
    assert len(salts) == 2 and len(pairs) == 3


def test_policy_comparison_includes_stronger_control():
    data = load("policy-summary")
    rows = data["confirmation"]
    assert all(
        r["valid"] and 0 < r["cpu_ns"] <= r["limit_ns"] == 2_000_000_000 for r in rows
    )
    assert len(rows) == len({(r["arm"], r["seed"]) for r in rows}) == 15
    for seed in (731, 1199, 3851):
        group = [r for r in rows if r["seed"] == seed]
        assert {r["arm"] for r in group} == {
            "adaptive",
            "uniform",
            "greedy",
            "largest",
            "random",
        }
        assert len({r["baseline"] for r in group}) == 1
        assert all(r["development_cases"] == 18 for r in group)
    assert sum(r["totals"][0] for r in rows if r["arm"] == "adaptive") == 14124
    assert sum(r["totals"][0] for r in rows if r["arm"] == "uniform") == 13688
