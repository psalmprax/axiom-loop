"""Recompute exact virtual prefixes at all starts in five remapped DQI windows."""

import argparse
import json
from bisect import bisect_left
from collections import Counter
from itertools import pairwise
from pathlib import Path

from apedp_dyn.omega_qdc_virtual import verify_virtual
from axiom_gtc.omega_qdc_virtual import propose
from omega_qdc4_dqi_virtual import profile
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import sha

PIN = "b0d6efe9c019cb80ab3f8efd3cade0ae501accecb15d67bd71b49908f8004637"
PAIRS = "7fd77c83a93c2e76e6d95c2df551f7c1d3501a5f1050d188b8742584ffc03863"
LEDGER = "e076ac1a68d7bf4abe7db371d513e00965902734609ae6fdad14f65f2e3f4388"
WITNESSES = [112457060, 117696206, 158618161, 165090751, 169386551]


def outside_profile(life, windows):
    """Sweep half-open source intervals while excluding a union of windows."""
    changes, excluded = Counter(), Counter()
    for _, start, stop, _ in life:
        if not 0 <= start < stop:
            raise ValueError("invalid lifetime")
        changes[start] += 1
        changes[stop] -= 1
    for start, stop in windows:
        if not 0 <= start < stop:
            raise ValueError("invalid window")
        excluded[start] += 1
        excluded[stop] -= 1
    points = sorted(changes.keys() | excluded.keys())
    active = inside = peak = steps = above = total_peak_steps = 0
    first = None
    for start, stop in pairwise(points):
        active += changes[start]
        inside += excluded[start]
        if active == 60:
            total_peak_steps += stop - start
        if inside:
            continue
        if active > 49:
            above += stop - start
        if active > peak:
            peak, first, steps = active, start, 0
        if active == peak:
            steps += stop - start
    return {
        "peak": peak,
        "earliest_peak": first,
        "peak_steps": steps,
        "over49_steps": above,
        "full_ledger_at_60": total_peak_steps,
    }


def study(src, ledger, removed):
    if (sha(src), sha(ledger), sha(removed)) != (PIN, LEDGER, PAIRS):
        raise ValueError("unrecognized circuit, cancellation proof or ledger")
    deleted = [int(l.split()[0]) for l in removed.read_text().splitlines()]
    life = [
        (int(q), int(a), int(b), kind)
        for q, a, b, kind in map(str.split, ledger.read_text().splitlines())
    ]
    rows = []
    for w in WITNESSES:
        if w in deleted:
            raise ValueError("deleted witness")
        point = w - bisect_left(deleted, w)
        live = [r for r in life if r[1] <= point < r[2]]
        if len(live) != 60:
            raise ValueError("witness did not survive")
        lo = min(a for _, a, _, _ in live)
        hi = max(b for _, _, b, _ in live)
        events, depth = window(src, lo, hi)
        starts, force = {}, {}
        intervals = {}
        for q, a, b, _ in life:
            if lo <= a < hi and not depth[a - lo] and b - a > 1:
                starts.setdefault(a - lo, []).append(q)
                force.setdefault(min(b, hi) - lo - 1, []).append(q)
                intervals[q, a - lo] = min(b, hi) - lo
        baseline = profile(life, lo, hi, [], point)
        options = []
        for cap in (8, 32, 96, 256):
            result = propose(events, starts, cap, force_close=force)
            try:
                proof = verify_virtual(events, starts, result, initial_depth=depth[0])
            except ValueError as ex:
                options.append({"cap": cap, "rejected": str(ex)})
                continue
            emitted = proof.pop("output")
            if any(not a <= b <= intervals[q, a] for q, a, b in result["ranges"]):
                raise ValueError("expired lifetime")
            ranges = [(q, a, b) for q, a, b in result["ranges"] if a < b]
            view = profile(life, lo, hi, ranges, point)

            def count(seq):
                return sum((o & 127) in (48, 49, 50) for o, *_ in seq)

            options.append(
                {
                    "cap": cap,
                    "virtual_prefixes": len(ranges),
                    "source_coordinate_profile": view,
                    "added_operations": len(emitted) - len(events),
                    "added_toffoli_like": count(emitted) - count(events),
                    "proof": {k: v for k, v in proof.items() if k != "ranges"},
                }
            )
        rows.append(
            {
                "original": w,
                "point": point,
                "window": [lo, hi],
                "baseline": baseline,
                "choices": options,
            }
        )
        print(
            point,
            [
                (
                    o["cap"],
                    o.get("source_coordinate_profile", {}).get("at_witness"),
                    o.get("added_toffoli_like"),
                    o.get("rejected"),
                )
                for o in options
            ],
            flush=True,
        )
    return {
        "source_sha256": PIN,
        "ledger_sha256": LEDGER,
        "proof_sha256": PAIRS,
        "outside": outside_profile(life, [r["window"] for r in rows]),
        "scope": "local prefix relations on source coordinates only",
        "windows": rows,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("src", "ledger", "removed", "out"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    a.out.write_text(json.dumps(study(a.src, a.ledger, a.removed), indent=2) + "\n")
