"""Human sign-off: the ledger is the only record of who promoted what.

The current incumbent is read from the ledger (the last ``promote`` record, or
the uniform baseline). A candidate that passes the statistical gate under
``--approval human`` is written as ``pending`` with a review packet; it becomes
the incumbent only when a person runs::

    python -m axiom_loop.approve RUN_DIR cand-3 --by NAME [--reject] [--note TEXT]

An approval is refused if the candidate's weights changed since it was gated,
or if a different model was promoted after it was gated (it must be re-gated
against the new incumbent). The running loop re-reads the ledger every
iteration, so an approval takes effect without restarting it.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .core import IntegrityError, Ledger, file_digest

BASELINE = "uniform"


def incumbent(records: list[dict[str, Any]]) -> str:
    tag = BASELINE
    for r in records:
        if r["kind"] == "promote":
            tag = r["payload"]["tag"]
    return tag


def _decided(records: list[dict[str, Any]]) -> set[str]:
    return {r["payload"]["tag"] for r in records if r["kind"] in ("approval", "rejection", "promote")}


def pending(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Gate-passed candidates awaiting a decision, and still gated against today's incumbent."""
    current, done = incumbent(records), _decided(records)
    out = {}
    for r in records:
        p = r["payload"]
        if r["kind"] == "gate" and p.get("status") == "pending" and p["tag"] not in done \
                and p["gated_against"] == current:
            out[p["tag"]] = p
    return out


def model_sha(records: list[dict[str, Any]], tag: str) -> str:
    shas = [r["payload"]["sha256"] for r in records if r["kind"] == "model" and r["payload"]["tag"] == tag]
    if not shas:
        raise ValueError(f"no model {tag!r} in the ledger")
    return shas[-1]


def decide(run_dir: str | Path, tag: str, by: str, approve: bool = True, note: str = "") -> str:
    if not by.strip():
        raise ValueError("a decision needs the name of the person making it")
    run_dir = Path(run_dir)
    led = Ledger(run_dir / "ledger.jsonl")         # verifies the whole chain
    records = led.records()
    waiting = pending(records)
    if tag not in waiting:
        gated = [r["payload"] for r in records if r["kind"] == "gate" and r["payload"].get("tag") == tag]
        if gated and gated[-1].get("status") == "pending" and tag not in _decided(records):
            raise ValueError(f"{tag} was gated against {gated[-1]['gated_against']}, but the incumbent is now "
                             f"{incumbent(records)}; it has to be re-gated")
        raise ValueError(f"{tag} is not awaiting a decision")
    sha = model_sha(records, tag)
    if file_digest(run_dir / "models" / tag / "model.safetensors") != sha:
        raise IntegrityError(f"{tag}: weights on disk differ from the gated model")
    record = {"tag": tag, "by": by, "note": note, "model_sha256": sha, "gated_against": waiting[tag]["gated_against"]}
    led.append("approval" if approve else "rejection", record)
    if approve:
        led.append("promote", {**record, "path": str(run_dir / "models" / tag)})
    return incumbent(led.records())


def main() -> None:
    ap = argparse.ArgumentParser(description="Approve or reject a gate-passed candidate")
    ap.add_argument("run_dir")
    ap.add_argument("tag", nargs="?")
    ap.add_argument("--by")
    ap.add_argument("--reject", action="store_true")
    ap.add_argument("--note", default="")
    ap.add_argument("--list", action="store_true", help="show candidates awaiting a decision")
    a = ap.parse_args()
    records = Ledger(Path(a.run_dir) / "ledger.jsonl").records()
    if a.list or not a.tag:
        print(f"incumbent: {incumbent(records)}")
        for tag, p in pending(records).items():
            print(f"pending: {tag}  ({p['reason']})  review: {p.get('review')}")
        return
    if not a.by:
        ap.error("--by NAME is required for a decision")
    print("incumbent:", decide(a.run_dir, a.tag, a.by, approve=not a.reject, note=a.note))


if __name__ == "__main__":
    main()
