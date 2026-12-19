"""Exploratory APEDP transfer. No updates, certification or promotion."""
import argparse
from pathlib import Path

import numpy as np

from .core import VerifierPin, file_digest
from .domains import apedp
from .research import discovery, run
from .research.cohort import dump


def expand(index):
    """Expand transferred MAG templates with signed shifts and nonlinear functions."""
    tok = {name: key for key, name in apedp.SYM.items()}
    templates = dict.fromkeys(tuple(x) for x in discovery.transfer_pool(index))
    leaves = [(tok[n],) for n in ("a", "b")]
    unary = [tok[n] for n in ("exp", "log", "sin", "cos", "sqrt", "sq", "neg")]
    c = tok["c"]
    for a in leaves + [(op, *x) for op in unary for x in leaves]:
        for op in ("+", "-", "*", "/"):
            for v in [(tok[op], *a, c), (tok[op], c, *a)]:
                templates[v] = None
                for outer in unary:
                    templates[outer, *v] = None
    for v in tuple(templates):
        if len(v) <= 4 and c in v:
            for op in unary:
                templates[op, *v] = None
        if len(v) <= 3 and c in v:
            for a in leaves:
                for op in ("+", "-", "*", "/"):
                    templates[tok[op], *v, *a] = None
    return list(templates)


def rank(templates, X, y, limit=8):
    """Fit one free parameter on a fixed grid, then screen on separate rows."""
    y = np.asarray(y, dtype=float)
    a, b = np.asarray(X, dtype=float).T
    if len(y) < 10 or len(y) != len(a) or not np.isfinite(y).all():
        raise ValueError("need finite paired measurements")
    c = np.linspace(-2.5, 2.5, 51)[:, None]
    unary = {"sq": np.square, "log": np.log, "sqrt": np.sqrt, "sin": np.sin,
             "cos": np.cos, "exp": np.exp, "neg": np.negative}
    binary = {"+": np.add, "*": np.multiply, "/": np.divide, "-": np.subtract}
    split = len(y)*2//3
    floor = .001*np.median(np.abs(y)) + 1e-12
    ranked = []
    with np.errstate(all="ignore"):
        for t in templates:
            if len(t) > apedp.MAX_NODES:
                raise ValueError("formula too long")
            stack = []
            for token in reversed(t):
                op = apedp.SYM[token]
                if op in binary:
                    stack.append(binary[op](stack.pop(), stack.pop()))
                elif op in unary:
                    stack.append(unary[op](stack.pop()))
                else:
                    stack.append({"a": a, "b": b, "c": c}[op])
            values = np.broadcast_to(stack.pop(), (len(c), len(y)))
            errors = np.minimum(np.abs(values-y)/(np.abs(y)+floor), 4.)
            losses = errors[:, :split].mean(axis=1)
            losses[~np.isfinite(values).all(axis=1)] = np.inf
            i = int(losses.argmin())
            if np.isfinite(losses[i]):
                ranked.append((float(errors[i, split:].mean()), len(t), t))
    picked, seen = [], set()
    for _, _, t in sorted(ranked):
        f = apedp.usable(t)
        if f is not None and f not in seen:
            picked.append(list(t))
            seen.add(f)
            if len(picked) == limit:
                break
    return picked


def probe(index, seed, n):
    pin = VerifierPin.create("apedp", apedp.ROOT, apedp.PIN_FILES)
    apedp._import()
    from apedp_referee import canonical_spec as spec
    status = spec.governance_manifest_status()
    status.pop("manifest_path", None)
    root = Path(apedp.ROOT)
    files = ("apedp_referee/canonical_preregistered_spec_v1.json", "specifications/governance_manifest.json")
    hashes = {p: file_digest(root / p) for p in files if (root / p).is_file()}
    catalogue = expand(index)
    old = discovery.transfer_pool(index)
    report = {"exploratory": True, "promotion_allowed": False, "governance": status,
              "hashes": hashes, "revision": pin.commit, "seed": seed, "templates": len(catalogue), "rows": []}
    for i, t in enumerate(apedp.make_tasks(seed, n)):
        previous = discovery.rank_templates(old, t["X"], t["y"])
        proposed = rank(catalogue, t["X"], t["y"], len(previous))
        if not len(proposed) == len(previous):
            raise ValueError("proposal counts differ")
        row = {"task": apedp.key(t), "count": len(previous)}
        for name, tokens in (("expanded", proposed), ("previous", previous)):
            row[name] = apedp.judge(t, tokens)
        report["rows"].append(row)
        print(i, row["previous"]["correct"], row["expanded"]["correct"], flush=True)
    pin.check()
    if any(file_digest(root / p) != v for p, v in hashes.items()):
        raise RuntimeError("APEDP changed during probe")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "data", "refs", "out", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--count", type=int, default=24)
    p.add_argument("--draw", type=int, default=71932)
    a = p.parse_args()
    if a.output.exists() or a.count < 1:
        p.error("use a new path and a positive task count")
    run.protocol(a.data, a.refs, a.out)
    model, _ = run.selected(a.parent, a.data, a.out, 0)
    dump(a.output, probe(model.index["mag"], a.draw, a.count))
