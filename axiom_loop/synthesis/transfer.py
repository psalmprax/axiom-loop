"""Refine transferred templates on visible rows before the APEDP judge fits them."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from .. import transfer_study
from ..core import VerifierPin
from ..domains import apedp
from ..research import run
from ..research.cohort import dump


def calibrated(tokens, X, y):
    """Multiple initial guesses and relative residuals for nonlinear constants."""
    import sympy as sp
    e, _ = apedp._fn(apedp.formula(tokens))
    params = sorted(e.atoms(sp.Float), key=str)
    if not params:
        return str(e)
    a, b = sp.symbols("a b")
    z = sp.symbols(f"z0:{len(params)}")
    fn = sp.lambdify([a, b, *z], e.xreplace(dict(zip(params, z))), "numpy")
    split = len(y)*2//3
    scale = np.abs(y) + 1e-3*np.median(np.abs(y)) + 1e-12

    def residual(theta):
        with np.errstate(all="ignore"):
            val = np.asarray(fn(*X.T, *theta))
            if np.iscomplexobj(val):
                return np.full_like(y, 1e6)
            return np.nan_to_num((val-y)/scale, nan=1e6, posinf=1e6, neginf=-1e6).clip(-1e6, 1e6)

    starts = [np.full(len(params), v) for v in np.linspace(-2.5, 2.5, 51) if abs(v) > .01]
    starts.sort(key=lambda t: float(np.mean(np.minimum(abs(residual(t)[:split]), 4))))
    best, error = None, float("inf")
    for start in starts[:3]:
        try:
            fit = least_squares(lambda t: residual(t)[:split], start, max_nfev=40, bounds=(-5., 5.))
            score = np.mean(abs(residual(fit.x)[split:]))
            if score < error:
                best, error = fit.x, score
        except (FloatingPointError, RuntimeError, ValueError, ZeroDivisionError, np.linalg.LinAlgError):
            continue
    if best is None or error >= 1.:
        return str(e)
    return str(e.xreplace({p: sp.Float(float(x)) for p, x in zip(params, best)}))


def judge(t, formulas):
    result = apedp.confirm(t, formulas)
    ok = result["confirmed"] and result["found_by"] == "search"
    if ok:
        X, y = np.asarray(t["X"]), np.asarray(t["y"])
        chosen = apedp._shape(result["law"], X)
        ok = any(apedp.same_shape(apedp._shape(f, X, y), chosen) for f in formulas)
    replication = apedp.replicate(t, result["law"]) if ok else None
    verified = bool(ok and replication["passed"])
    correct = bool(verified and apedp.agreement(t, result["law"])["right"])
    return dict(result, replication=replication, verified=verified, correct=correct)


def diversify(templates):
    """Compose the free constant with both operand orders of learned expressions."""
    sym = {v: k for k, v in apedp.SYM.items()}
    library = dict.fromkeys(templates)
    for p in templates:
        if len(p) > 3 or sym["c"] in p:
            continue
        for op in ("+", "-", "/", "*"):
            library[(sym[op], sym["c"], *p)] = None
            library[(sym[op], *p, sym["c"])] = None
    return list(library)


def score(args):
    t, templates, diverse = args
    proposals = transfer_study.rank(templates, t["X"], t["y"])
    X, y = np.asarray(t["X"]), np.asarray(t["y"])
    if diverse:
        pool = diversify(templates)
        # Replacing constants may collapse multiple distinct symbolic templates.
        # Deduplicate after fitting and keep the original proposal budget.
        ranked = transfer_study.rank(pool, X, y, limit=24)
        chosen = {}
        for p in ranked:
            f = calibrated(p, X, y)
            chosen[f] = None
            if len(chosen) == len(proposals):
                break
        for p in proposals:
            if len(chosen) == len(proposals):
                break
            chosen[apedp.usable(p)] = None
        refined = list(chosen)
    else:
        refined = [calibrated(p, X, y) for p in proposals]
    return {"key": apedp.key(t), "count": len(proposals), "refined": refined,
            "prior": apedp.judge(t, proposals), "calibrated": judge(t, refined)}


def study(root, dest, workers, n, seed, diverse=False):
    if dest.exists() or n < 1:
        raise ValueError("use a new path and a positive sample size")
    run.protocol(root / "data", root / "refs", root / "out")
    model, _ = run.selected(root / "parent", root / "data", root / "out", 0)
    pin = VerifierPin.create("apedp", apedp.ROOT, apedp.PIN_FILES)
    apedp._import()
    from apedp_referee import canonical_spec
    status = canonical_spec.governance_manifest_status()
    status.pop("manifest_path", None)
    templates = transfer_study.expand(model.index["mag"])
    tasks = apedp.make_tasks(seed, n)
    result = dict(revision=pin.commit, status=status, seed=seed, diverse=diverse, promotion_allowed=False, rows=[])
    with ProcessPoolExecutor(workers) as pool:
        for i, row in enumerate(pool.map(score, [(t, templates, diverse) for t in tasks])):
            result["rows"].append(row)
            print(i, row["prior"]["correct"], row["calibrated"]["correct"], flush=True)
    pin.check()
    dump(dest, result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--seed", type=int, default=1210207)
    p.add_argument("--n", type=int, default=32)
    p.add_argument("--diverse", action="store_true")
    study(**vars(p.parse_args()))
