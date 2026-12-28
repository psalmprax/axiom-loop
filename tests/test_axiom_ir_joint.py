import json
from copy import deepcopy
from itertools import product
from pathlib import Path

import numpy as np
import pytest
from apedp_dyn.axiom_ir_certificate import verify_ff
from apedp_dyn.axiom_ir_schedule import verify_schedule

from axiom_loop.ir.compiler import import_ff_payload
from axiom_loop.ir.joint import alternative, extract
from axiom_loop.ir.rev import Node, Program, emit, search


def job(offset, starts=(0,)):
    # XOR a product into four distinct outputs, sharing one temporary.
    ref = [["CCX", 0, 1, t] for t in range(2, 6)]
    tmp = [["CCX", 0, 1, 6]] + [["CX", 6, t] for t in range(2, 6)] + [["CCX", 0, 1, 6]]
    return {
        "wires": list(range(offset, offset + 6)),
        "reference": ref,
        "choices": [
            {"gates": ref, "scratch": 0, "starts": list(starts)},
            {"gates": tmp, "scratch": 1, "starts": list(starts)},
        ],
    }


def test_matches_exhaustive_overlaps_and_reuse():
    for delay, cap in product((0, 3, 6), range(3)):
        jobs = [job(0), job(6, (delay,))]
        plan = extract(jobs, 12, cap)
        assert plan["certificate"]["status"] == "EXACT_CLEAN_SCHEDULE"
        expected = min(
            (8 - 2 * (a + b), 8 + 2 * (a + b), peak)
            for a, b in product((0, 1), repeat=2)
            for peak in [a + b if delay < 6 else max(a, b)]
            if peak <= cap
        )
        assert (
            tuple(plan["metrics"][m] for m in ("toffoli", "gates", "scratch"))
            == expected
        )
    flexible = extract([job(0), job(6, (0, 6))], 12, 1)
    assert flexible["placements"][1]["start"] == 6
    assert flexible["metrics"]["toffoli"] == 4


def test_reject_incomplete_forged_or_conflicting_schedule():
    jobs = [job(0), job(6)]
    original = extract(jobs, 12, 2)
    for fault in ("collision", "gate", "metric", "start", "duplicate", "choice"):
        r = deepcopy(original)
        if fault == "collision":
            r["placements"][1]["slots"] = r["placements"][0]["slots"]
        if fault == "gate":
            r["stream"].pop()
        if fault == "metric":
            r["metrics"]["gates"] = 0
        if fault == "start":
            r["placements"][0]["start"] = -1
        if fault == "duplicate":
            r["placements"].append(r["placements"][0])
        if fault == "choice":
            r["placements"][0]["choice"] = True
        with pytest.raises(ValueError):
            verify_schedule(jobs, 12, 2, r)
    assert extract([job(0), job(0)], 6, 1)["status"] == "INFEASIBLE_IN_FINITE_PORTFOLIO"
    jobs[0]["choices"][1]["gates"].append(["Z", 0])
    with pytest.raises(ValueError):
        extract(jobs, 12, 1)


def test_ff_contract_and_exact_schedule():
    folder = Path(__file__).resolve().parents[2] / "axiom-gtc/docs/evidence/axiom-ir-r2"
    jobs = []
    for degree, offset in [(12, 0), (24, 36)]:
        raw = json.loads((folder / f"gf{degree}-r2-final-mul.json").read_bytes())
        _, circuit, _ = import_ff_payload(raw)
        assert verify_ff(raw)["basis_pairs"] == degree**2
        for key, value in [
            ("inputs", ["right", "left", "target"]),
            ("outputs", []),
            ("scratch", False),
            ("target_initial_state", "zero"),
            ("bank_width", float(degree)),
        ]:
            bad = deepcopy(raw)
            bad["interface"][key] = value
            for check in (import_ff_payload, verify_ff):
                with pytest.raises(ValueError):
                    check(bad)
        jobs.append(
            {
                "wires": list(range(offset, offset + 3 * degree)),
                "reference": raw["gates"],
                "choices": [alternative(circuit, [0])],
            }
        )
    result = extract(jobs, 108, 0)
    assert result["metrics"] == {
        "width": 108,
        "scratch": 0,
        "gates": 2271,
        "toffoli": 141,
        "duration": 1859,
    }


def test_rev_recompute_plan_fits_overlapping_dependency():
    p = Program(
        3,
        (Node("and", 0, 1), Node("xor", 1, 3), Node("and", 2, 4), Node("xor", 0, 5)),
        (6,),
    )
    # q3 ^= x0 XOR x2*(x1 XOR x0*x1)
    # Use a direct phase-free reference with an explicit clean workspace
    # converted to arbitrary borrowed wires by a four-gate commutator.
    ref = [
        ["CX", 0, 3],
        ["CCX", 2, 1, 3],
        ["CCX", 0, 1, 4],
        ["CCX", 4, 2, 3],
        ["CCX", 0, 1, 4],
        ["CCX", 4, 2, 3],
    ]
    choices = []
    for budget in (3, 4):
        c = emit(p, search(p, budget)["actions"], budget)
        choice = alternative(c, [0])
        choice["gates"] = [[op, *(q + (q >= 4) for q in qs)] for op, *qs in c.gates]
        choices.append(choice)
    j = {"wires": list(range(5)), "reference": ref, "choices": choices}
    assert extract([j], 5, 3)["metrics"]["scratch"] == 3
    assert extract([j], 5, 4)["metrics"]["scratch"] == 4


def test_cancel_replay_guards_and_interference(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "scripts/research")
    )
    from axiom_ir_r3_cancel import propose, replay

    ops = np.array([33, 33, 33, 129, 33, 33, 1], dtype="u1")
    ctrl = np.array([0, 2, 0, 1, 1])
    target = np.array([1, 1, 1, 2, 2])
    pairs = list(propose(ops, ctrl, target))
    assert pairs == [(0, 2)]
    assert replay(ops, ctrl, target, pairs) == [0, 2]
    with pytest.raises(ValueError):
        replay(ops, ctrl, target, [(4, 5)])
    ctrl[1] = 1
    with pytest.raises(ValueError):
        replay(ops, ctrl, target, [(0, 2)])


def test_long_chain_checkpoint_recomputation():
    from axiom_loop.ir.rev import checkpoint_chain, verify_program

    p = Program(
        3,
        (Node("and", 0, 1),) + tuple(Node("xor", i + 2, i % 3) for i in range(1, 64)),
        (66,),
    )
    r = checkpoint_chain(p, 7)
    assert r["peak"] == 7
    assert len(r["actions"]) == 1459
    assert verify_program(p, emit(p, r["actions"], 7))["assignments"] == 16
    assert checkpoint_chain(p, 6)["status"] == "UNKNOWN_LIMIT"
    assert checkpoint_chain(p, 7, max_actions=100)["status"] == "UNKNOWN_LIMIT"
    with pytest.raises(ValueError):
        checkpoint_chain(Program(2, (Node("and", 0, 1), Node("xor", 0, 1)), (3,)), 2)


def test_unmodified_ledger_counts_union_once(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "scripts/research")
    )
    from axiom_ir_r3_windows import outside_profile

    life = [(i, 1, 13, "ZERO") for i in range(60)]
    assert outside_profile(life, [(1, 4), (3, 5), (8, 10)]) == {
        "peak": 60,
        "earliest_peak": 5,
        "peak_steps": 6,
        "over49_steps": 6,
        "full_ledger_at_60": 12,
    }
    assert outside_profile(life, [(1, 13)])["peak"] == 0


def test_finite_solver_against_enumeration_and_timeout(monkeypatch):
    from random import Random
    from types import SimpleNamespace

    rng = Random(782)
    for _ in range(18):
        jobs = [job(6 * rng.randrange(3), rng.sample(range(15), 2)) for _ in range(4)]
        cap = rng.randrange(3)
        best = None
        for plan in product(
            *[
                [(j, t) for j, c in enumerate(row["choices"]) for t in c["starts"]]
                for row in jobs
            ]
        ):
            available, occupancy = {}, [0] * 20
            for row, (choice, start) in zip(jobs, plan):
                wire = row["wires"][0]
                if start < available.get(wire, 0):
                    break
                available[wire] = start + (6 if choice else 4)
                if choice:
                    for tick in range(start, start + 6):
                        occupancy[tick] += 1
            else:
                if max(occupancy) <= cap:
                    count = sum(j for j, t in plan)
                    metric = (16 - 2 * count, 16 + 2 * count, max(occupancy))
                    best = metric if best is None else min(best, metric)
        result = extract(jobs, 18, cap)
        if best is None:
            assert result["status"] == "INFEASIBLE_IN_FINITE_PORTFOLIO"
        else:
            assert (
                tuple(result["metrics"][m] for m in ("toffoli", "gates", "scratch"))
                == best
            )
    monkeypatch.setattr(
        "axiom_loop.ir.joint.milp", lambda *a, **k: SimpleNamespace(status=1)
    )
    assert extract([job(0)], 6, 1)["status"] == "UNKNOWN"
