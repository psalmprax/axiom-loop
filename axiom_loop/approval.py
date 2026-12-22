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

from . import memory
from .core import IntegrityError, Ledger, digest, file_digest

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
    events = [("approval" if approve else "rejection", record)]
    if approve:
        events.append(("promote", {**record, "path": str(run_dir / "models" / tag)}))
    led.append_many(events, expected_head=led.head)
    return incumbent(led.records())


# ---------------------------------------------------------------------------------------------
# Self-rewriting loop (rsi.py): what gets promoted is a whole system - weights, rules and genes
# ---------------------------------------------------------------------------------------------
def is_v2(records: list[dict[str, Any]]) -> bool:
    return any(r["kind"] == "operator_card" and r["payload"].get("version") == 2 for r in records)


def system(records: list[dict[str, Any]]) -> dict[str, Any]:
    """The current system: the starting one from the operator card, replaced by each promotion."""
    card = next((r["payload"] for r in records if r["kind"] == "operator_card" and r["payload"].get("version") == 2), None)
    if card is None:
        raise ValueError("not a self-rewriting run")
    cur = {"weights": None, "rules": card["rules"], "genes": card["genes"]}
    for r in records:
        if r["kind"] == "promote":
            cur = {k: r["payload"][k] for k in ("weights", "rules", "genes")}
    return cur


def system_id(sys: dict[str, Any]) -> str:
    return digest({k: sys[k] for k in ("weights", "rules", "genes")})[:12]


def pending2(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Certified systems awaiting a person, and still certified against today's system."""
    now = system_id(system(records))
    done = {r["payload"]["tag"] for r in records if r["kind"] in ("approval", "rejection")}
    return {r["payload"]["tag"]: r["payload"] for r in records
            if r["kind"] == "pending" and r["payload"]["tag"] not in done and r["payload"]["gated_against"] == now}


def check_model(path: Path, record: dict, backend: str) -> None:
    """Bind the complete inference artifact to the training or gate record."""
    name = memory.FILE if backend == "memory" else "model.safetensors"
    expected = record.get("model_sha256", record.get("sha256"))
    if not (path / name).is_file() or file_digest(path / name) != expected:
        raise IntegrityError(f"{path.name}: weights on disk differ from the recorded model")
    if "config_sha256" in record:
        cfg = path / "config.json"
        if not cfg.is_file() or file_digest(cfg) != record["config_sha256"]:
            raise IntegrityError(f"{path.name}: model configuration changed")


def decide2(run_dir: str | Path, tag: str, by: str, approve: bool = True, note: str = "") -> str:
    if not by.strip():
        raise ValueError("a decision needs the name of the person making it")
    run_dir = Path(run_dir)
    led = Ledger(run_dir / "ledger.jsonl")
    records = led.records()
    waiting = pending2(records)
    if tag not in waiting:
        done = {r["payload"]["tag"] for r in records if r["kind"] in ("approval", "rejection")}
        if tag not in done and any(r["kind"] == "pending" and r["payload"]["tag"] == tag for r in records):
            raise ValueError(f"{tag} was certified against an earlier system; it has to be re-certified")
        raise ValueError(f"{tag} is not awaiting a decision")
    p = waiting[tag]
    check_model(run_dir / "models" / p["weights"], p, p.get("backend", "neox"))
    events = [("approval" if approve else "rejection", {"tag": tag, "by": by, "note": note})]
    if approve:
        events.append(("promote", {**{k: v for k, v in p.items() if k not in ("tag", "review")}, "by": by}))
    led.append_many(events, expected_head=led.head)
    return system_id(system(led.records()))


def main() -> None:
    ap = argparse.ArgumentParser(description="Approve or reject a candidate that passed its tests")
    ap.add_argument("run_dir")
    ap.add_argument("tag", nargs="?")
    ap.add_argument("--by")
    ap.add_argument("--reject", action="store_true")
    ap.add_argument("--note", default="")
    ap.add_argument("--list", action="store_true", help="show candidates awaiting a decision")
    a = ap.parse_args()
    records = Ledger(Path(a.run_dir) / "ledger.jsonl").records()
    v2 = is_v2(records)
    if a.list or not a.tag:
        if v2:
            print(f"system: {system_id(system(records))} (weights {system(records)['weights']})")
            for tag, p in pending2(records).items():
                print(f"pending: {tag}  review: {p.get('review')}")
        else:
            print(f"incumbent: {incumbent(records)}")
            for tag, p in pending(records).items():
                print(f"pending: {tag}  ({p['reason']})  review: {p.get('review')}")
        return
    if not a.by:
        ap.error("--by NAME is required for a decision")
    fn = decide2 if v2 else decide
    print("now:", fn(a.run_dir, a.tag, a.by, approve=not a.reject, note=a.note))


if __name__ == "__main__":
    main()
