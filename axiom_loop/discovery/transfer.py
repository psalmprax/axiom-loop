"""Transfer MAG programs, enumerate nonlinear extensions and fit on visible APEDP rows."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import itertools
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from .. import transfer_study
from ..core import VerifierPin, digest
from ..domains import apedp
from ..research import run
from ..research.cohort import dump
from ..synthesis.transfer import judge, calibrated


ID = {s: i for i, s in apedp.SYM.items()}
UNARY = {"sin": np.sin, "cos": np.cos, "exp": np.exp, "log": np.log,
         "sqrt": np.sqrt, "neg": np.negative, "sq": np.square}
BINARY = {"+": np.add, "*": np.multiply, "-": np.subtract, "/": np.divide}


@lru_cache(maxsize=5)
def expressions(size):
    if not 1 <= size <= apedp.MAX_NODES:
        raise ValueError("outside transfer grammar")
    if size == 1:
        return [(ID[x],) for x in ("a", "b", "c")]
    out = [(ID[f], *x) for f in UNARY for x in expressions(size-1)]
    for i in range(1, size-1):
        for x, y in itertools.product(expressions(i), expressions(size-i-1)):
            for op in BINARY:
                if op in "+*" and x > y:
                    continue
                out.append((ID[op], *x, *y))
    return out


def catalogue(transferred):
    result = dict.fromkeys(map(tuple, transferred))
    for n in range(3, 6):
        for p in expressions(n):
            if (ID["c"] in p and (ID["a"] in p or ID["b"] in p)
                    and any(apedp.SYM[k] in UNARY or k == ID["/"] for k in p)):
                result[p] = None
    return tuple(result)


def values(p, x, constants):
    stack = []
    it = iter(reversed(constants))
    for t in reversed(p):
        s = apedp.SYM[t]
        if s in UNARY:
            stack.append(UNARY[s](stack.pop()))
        elif s in BINARY:
            stack.append(BINARY[s](stack.pop(), stack.pop()))
        else:
            stack.append(next(it) if s == "c" else x[:, int(s == "b")])
    return stack[0]


def fit(pool, X, y, limit=8):
    """Coarse screen, relative refit, then rank on the untouched last third."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    if not 1 <= limit <= 16 or len(y) < 60 or X.shape != (len(y), 2):
        raise ValueError("invalid regression budget or input")
    split = len(y)*2//3
    scale = abs(y)+1e-3*np.median(abs(y[:split]))+1e-12
    grid = np.r_[np.linspace(-2.2, -.1, 43), np.linspace(.1, 2.2, 43)]
    two = np.r_[np.arange(-2, 0, .4), np.arange(.4, 2.1, .4)]
    starts = {1: grid[:, None], 2: np.array(list(itertools.product(two, repeat=2)))}
    scored = []
    with np.errstate(all="ignore"):
        for p in pool:
            count = p.count(ID["c"])
            if count not in starts:
                continue
            params = starts[count]
            z = values(p, X[:36], params.T[:, :, None])
            err = np.abs((z-y[:36])/scale[:36])
            loss = np.where(np.isfinite(err), np.minimum(err, 5.), 10.).mean(axis=-1)
            i = int(loss.argmin())
            if loss[i] < 3:
                scored.append((float(loss[i]), p, params[i]))
        final = []
        for _, p, start in sorted(scored, key=lambda a: (a[0], len(a[1]), a[1]))[:48]:
            def residual(c):
                v = values(p, X, c)
                return np.nan_to_num((v-y)/scale, nan=1e5, posinf=1e5, neginf=-1e5).clip(-1e5, 1e5)
            try:
                result = least_squares(lambda c: residual(c)[:split], start, bounds=(-5., 5.), max_nfev=48)
                score = np.mean(np.minimum(abs(residual(result.x)[split:]), 4.))
                final.append((float(score), p, result.x))
            except (ValueError, FloatingPointError, np.linalg.LinAlgError):
                continue
        selected = {}
        for loss, p, params in sorted(final, key=lambda a: (a[0], len(a[1]), a[1])):
            f = apedp.formula(p)
            # Replace simultaneous placeholders before simplification, including divisors.
            for j in range(len(params)):
                f = f.replace(repr(apedp.PLACEHOLDERS[j]), f"PARAM{j}")
            for j, v in enumerate(params):
                f = f.replace(f"PARAM{j}", f"({float(v)!r})")
            try:
                expr, fn = apedp._fn(f)
                probe = apedp._values(fn, apedp.GRID)
                if not np.all(np.isfinite(probe)) or np.ptp(probe) < 1e-9:
                    continue
                selected.setdefault(str(expr), dict(program=p, loss=loss))
            except (ValueError, OverflowError, TypeError, ZeroDivisionError):
                continue
            if len(selected) == limit:
                break
    return selected


def score(args):
    task, transferred = args
    X, y = np.array(task["X"]), np.array(task["y"])
    original = transfer_study.rank(transferred, X, y)
    prior = [calibrated(t, X, y) for t in original]
    pool = catalogue(transferred)
    proposals = fit(pool, X, y, len(prior))
    final = list(dict.fromkeys([*proposals, *prior, *(apedp.usable(p) for p in original)]))
    final = [x for x in final if x][:len(prior)]
    if len(final) != len(prior):
        raise ValueError("inconsistent proposal counts")
    return dict(key=apedp.key(task), prior=judge(task, prior), candidate=judge(task, final),
                formulas=final, proposals=proposals)


def study(root, dest, workers=3, seed=7623191, n=48):
    if dest.exists() or n < 1:
        raise ValueError("fresh path and positive count required")
    run.protocol(root / "data", root / "refs", root / "out")
    model, _ = run.selected(root / "parent", root / "data", root / "out", 0)
    pin = VerifierPin.create("apedp", apedp.ROOT, apedp.PIN_FILES)
    apedp._import()
    from apedp_referee import canonical_spec
    status = canonical_spec.governance_manifest_status()
    status.pop("manifest_path", None)
    formulas = transfer_study.expand(model.index["mag"])
    result = dict(seed=seed, n=n, transferred=len(formulas), total=len(catalogue(formulas)),
                  source=digest(formulas), status=status, revision=pin.commit,
                  promotion_allowed=False, rows=[])
    with ProcessPoolExecutor(workers) as pool:
        for i, row in enumerate(pool.map(score, [(t, formulas) for t in apedp.make_tasks(seed, n)])):
            result["rows"].append(row)
            print(i, row["prior"]["correct"], row["candidate"]["correct"], flush=True)
    pin.check()
    dump(dest, result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--seed", type=int, default=7623191)
    p.add_argument("--n", type=int, default=48)
    study(**vars(p.parse_args()))
