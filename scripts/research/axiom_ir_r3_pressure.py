"""Generate exact fixed-ledger pressure bounds for the pinned R3 decoder."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from axiom_loop.ir.pressure import minimum_disturbance


def study(ledger, idle):
    source = ledger.read_bytes()
    slots = idle.read_bytes()
    if (
        sha256(source).hexdigest()
        != "e076ac1a68d7bf4abe7db371d513e00965902734609ae6fdad14f65f2e3f4388"
    ):
        raise ValueError("unrecognized ledger")
    if sha256(slots).hexdigest() != "2c1a382182e89ca1aba7851e922eb5be3a88fbfd875fc36c4eb32e2a6e0ed73a":
        raise ValueError("unrecognized idle data")
    intervals = [
        (int(a), int(b)) for _, a, b, _ in map(bytes.split, source.splitlines())
    ]
    extra = [(int(a), int(b)) for _, a, b in map(bytes.split, slots.splitlines())]
    rows = []
    for mode, available in (("dedicated", []), ("optimistic_idle", extra)):
        for cap in (60, 59, 54, 49):
            witness, report = minimum_disturbance(intervals, available, cap)
            rows.append(
                {"mode": mode, "scratch_cap": cap, **report, "witness": witness}
            )
            print(mode, cap, report, flush=True)
    return {
        "scope": "fixed half-open source intervals, idealized deletion bound only",
        "ledger_sha256": sha256(source).hexdigest(),
        "idle_sha256": sha256(slots).hexdigest(),
        "intervals": len(intervals),
        "idle_intervals": len(extra),
        "rows": rows,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("ledger", "idle", "out"):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    args.out.write_text(json.dumps(study(args.ledger, args.idle)) + "\n")
