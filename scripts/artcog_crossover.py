"""Research-only crossover replay, not an engine or acceptance-policy change.

Validate complete scorer-price metadata. Recorded event sequences are censored
observations; repricing is counterfactual, never an actual solve-rate trial.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
from collections import defaultdict

SCHEMA = "neox-scorer-v1"
SCORER_PATHS = ("fresh", "one_more", "three_new")
MATCH = ("model_id", "checkpoint_revision", "hardware_id", "threads", "batch")
FACTORS = (1, 1.5, 2, 4)
KINDS = {"model", "search", "judge", "setup", "memory"}

def _positive(value, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("numeric cost required")
    if not math.isfinite(value) or value < 0 or (value == 0 and not allow_zero):
        raise ValueError("invalid cost")
    return value

def _int(value):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError("positive integer required")
    return value

def validate_trace(records):
    """Return measured medians keyed by (length, path), without extrapolation."""
    prices = {}
    identity = None
    for r in records:
        if r.get("schema") != SCHEMA or r.get("mode") not in ("measured", "simulated"):
            raise ValueError("unsupported schema or mode")
        for field in ("model_id", "checkpoint_revision", "hardware_id", "backend"):
            if not isinstance(r.get(field), str) or not r[field].strip():
                raise ValueError("missing scorer identity")
        _int(r["threads"])
        _int(r["batch"])
        key = (_int(r["length"]), r["path"])
        if key[1] not in SCORER_PATHS or key in prices:
            raise ValueError("unsupported or duplicate price")
        current = tuple(r[k] for k in (*MATCH, "backend", "mode"))
        if identity is None:
            identity = current
        elif identity != current:
            raise ValueError("mixed scorer identity")
        s = r["samples_us"]
        if not isinstance(s, list) or not s:
            raise ValueError("missing timing samples")
        prices[key] = statistics.median(_positive(v) for v in s)
    if not prices:
        raise ValueError("empty price trace")
    return identity, prices

def measured_ratios(baseline, candidate):
    """Compare measured matching paths only; output remains replay pricing."""
    a, p = validate_trace(baseline)
    b, q = validate_trace(candidate)
    if a[:len(MATCH)] != b[:len(MATCH)] or a[-1] != "measured" or b[-1] != "measured":
        raise ValueError("measured scorer identities must match")
    if p.keys() != q.keys():
        raise ValueError("incomplete matched paths")
    return {k: p[k]/q[k] for k in p}

def price_trace(events, prices, budget_us, factor=1):
    """Whole-event chronological replay. A returned solve was recorded, not predicted.

    Each event has measured or explicitly fixture cost_us. A model event's
    complete (length,path) key must exist. Factor is hypothetical unless
    supplied by measured_ratios; even then this is only replay.
    """
    budget = _positive(budget_us, True)
    if isinstance(factor, dict):
        if set(factor) != set(prices):
            raise ValueError("unmatched factor paths")
        for f in factor.values():_positive(f)
    else:
        _positive(factor)
    entries = []
    for e in events:
        k = e.get("kind")
        if k not in KINDS:
            raise ValueError("unknown event")
        cost = _positive(e.get("cost_us"), True)
        if k == "model":
            key = (_int(e["length"]), e["path"])
            if key not in prices:
                raise ValueError("missing scorer path")
            _positive(prices[key])
            _positive(cost)
            f = factor[key] if isinstance(factor, dict) else factor
            cost = cost / _positive(f)
        solved = e.get("verified", False)
        if not isinstance(solved, bool) or (solved and (k != "judge" or not isinstance(e.get("evidence_id"), str) or not e["evidence_id"])):
            raise ValueError("verified outcome requires recorded judge evidence")
        entries.append((cost, solved))
    spent = 0.0
    count = 0
    for cost, solved in entries:
        if cost > budget-spent:
            return {"mode": "replay", "spent_us": spent, "events": count, "recorded_solve": False, "reason": "budget"}
        spent += cost
        count += 1
        if solved:
            return {"mode": "replay", "spent_us": spent, "events": count, "recorded_solve": True, "reason": "recorded_judge"}
    return {"mode": "replay", "spent_us": spent, "events": count, "recorded_solve": False, "reason": "trace_exhausted"}

def paired_interval(rows, draws=10000, seed=2512):
    """Family-stratified paired bootstrap, each task counted exactly once."""
    _int(draws)
    groups = defaultdict(list)
    ids = set()
    for r in rows:
        key = (r["family"], r["task_id"])
        if key in ids or not all(isinstance(v, str) and v for v in key):
            raise ValueError("duplicate or invalid task identity")
        ids.add(key)
        if type(r["candidate"]) is not bool or type(r["baseline"]) is not bool:
            raise ValueError("outcome must be boolean")
        groups[key[0]].append(int(r["candidate"])-int(r["baseline"]))
    if not ids:
        raise ValueError("no paired observations")
    rng = random.Random(seed)
    n = len(ids)
    values = sorted(sum(sum(rng.choice(g) for _ in g) for g in groups.values())/n for _ in range(draws))
    return {"n": n, "difference": sum(map(sum, groups.values()))/n,
            "lower95": values[int(.025*(draws-1))], "upper95": values[int(.975*(draws-1))]}

def _digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def validate_memory(records, namespace):
    """Check a content-addressed, append-only proposal/counterexample snapshot.
    Namespace pins source, checker, and contract versions; hashes certify
    integrity only. Replayed proposals must be independently re-judged.
    """
    if not isinstance(namespace, dict) or set(namespace) != {"source", "checker", "contract"} or not all(isinstance(v, str) and v for v in namespace.values()):
        raise ValueError("missing version namespace")
    head = _digest(namespace)
    seen = set()
    for record in records:
        body = {k:v for k,v in record.items() if k != "digest"}
        if set(body) != {"previous", "namespace", "kind", "task_id", "candidate", "evidence_id"}:
            raise ValueError("invalid memory record")
        if body["namespace"] != namespace or body["previous"] != head or record.get("digest") != _digest(body):
            raise ValueError("memory integrity/version mismatch")
        if body["kind"] not in ("proposal", "counterexample") or not all(isinstance(body[k], str) and body[k] for k in ("task_id","candidate","evidence_id")):
            raise ValueError("invalid record")
        key = (body["task_id"], body["candidate"], body["kind"], body["evidence_id"])
        if key in seen:
            raise ValueError("duplicate evidence")
        seen.add(key)
        head = record["digest"]
    return head

def append_memory(records, namespace, *, kind, task_id, candidate, evidence_id):
    body = dict(previous=validate_memory(records, namespace), namespace=dict(namespace),
                kind=kind, task_id=task_id, candidate=candidate, evidence_id=evidence_id)
    next_records = [*records, dict(body, digest=_digest(body))]
    validate_memory(next_records, namespace)
    return next_records

def dump_memory(stream, records, namespace):
    """Serialize a validated snapshot to caller-owned storage."""
    head = validate_memory(records, namespace)
    json.dump(dict(schema="artcog-search-memory-v1", namespace=namespace,
                   records=records, head=head), stream, sort_keys=True, allow_nan=False)
    return head

def load_memory(stream, namespace, *, expected_head):
    """Reload a snapshot pinned to an independently retained expected head."""
    snapshot = json.load(stream)
    if snapshot.get("schema") != "artcog-search-memory-v1" or snapshot.get("namespace") != namespace:
        raise ValueError("unsupported snapshot")
    records = snapshot["records"]
    computed = validate_memory(records, namespace)
    if computed != snapshot.get("head") or computed != expected_head:
        raise ValueError("snapshot head mismatch")
    return records

def fixture():
    records = [dict(schema=SCHEMA, model_id="fixture", checkpoint_revision="0", hardware_id="fixture",
                    backend="fixture", threads=1, batch=1, length=8, path=p,
                    samples_us=[400], mode="simulated") for p in SCORER_PATHS]
    _, prices = validate_trace(records)
    events = [dict(kind="model", length=8, path="fresh", cost_us=400),
              dict(kind="search", cost_us=200), dict(kind="model", length=8, path="one_more", cost_us=400),
              dict(kind="model", length=8, path="three_new", cost_us=400),
              dict(kind="judge", cost_us=600, verified=True, evidence_id="fixture-judge")]
    outcomes = {str(f):price_trace(events, prices, 1500, f) for f in FACTORS}
    if outcomes["1"]["recorded_solve"] or not outcomes["2"]["recorded_solve"]:
        raise RuntimeError("fixture failed")
    return {"mode":"fixture", "checks_passed":True, "factor_replay":outcomes, "verdict":"simulation_only"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--study", action="store_true")
    args = parser.parse_args()
    if args.study:
        print(json.dumps({"mode":"study", "verdict":"blocked", "reason":"matching live scorer and fresh timed search runs required"}))
        return 2
    print(json.dumps(fixture(), sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
