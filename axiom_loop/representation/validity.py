"""Effective laws and where they stop being valid (workstreams W12 and W15).

A general law reduces to a simpler one in a limit. These tools prove the limit, list the
correction terms, find where the simple law leaves a tolerance, and do the last two from
measurements alone: detect the breakdown and propose the next term.
"""
import numpy as np
from scipy.optimize import brentq, curve_fit
import sympy as sp

from .verdict import Verdict


def kinetic_energy():
    """Relativistic and classical kinetic energy in units of m c^2, as functions of beta = v/c."""
    beta = sp.Symbol("beta", positive=True)
    return 1 / sp.sqrt(1 - beta ** 2) - 1, beta ** 2 / 2, beta


def corrections(general, small, order):
    """The first terms of the general law in the small parameter."""
    return sp.series(general, small, 0, order).removeO()


def nested(general, effective, small) -> Verdict:
    """Does the general law contain the effective one as its limit?"""
    limit = sp.limit(general / effective, small, 0)
    if limit == 1:
        return Verdict("proved", "the ratio of the two laws tends to 1 in the limit")
    return Verdict("refuted", "the ratio of the two laws does not tend to 1", witness=limit)


def boundary(general, effective, variable, tolerance, low, high):
    """Where the effective law first deviates from the general one by `tolerance` (relative)."""
    gap = sp.lambdify(variable, sp.Abs(general / effective - 1) - tolerance, "numpy")
    if gap(low) > 0 or gap(high) < 0:
        raise ValueError("the tolerance is not crossed inside the interval")
    return float(brentq(gap, low, high))


def detect_breakdown(x, y, law, tolerance=0.01, window=0.02):
    """From measurements alone: where a fitted simple law fails, and the leading correction.

    Fits y = c law(x) (1 + k x^p) where the correction is still small, rounds p to a whole
    power when it is close to one and refits, then reports c, the first x at which the simple
    law is off by more than the tolerance, and the proposed next term c k x^p law(x)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    order = np.argsort(x)
    x, y = x[order], y[order]
    ratio = y / law(x)
    start = ratio[0]
    keep = np.abs(ratio / start - 1) <= window
    if keep.sum() < 6:
        raise ValueError("too few measurements where the simple law nearly holds")
    (c, k, p), _ = curve_fit(lambda v, c, k, p: c * (1 + k * v ** p), x[keep], ratio[keep], p0=(start, 1.0, 2.0),
                             maxfev=20000)
    fitted = float(p)
    if abs(p - round(p)) < 0.25 and round(p) >= 1:
        p = float(round(p))
        (c, k), _ = curve_fit(lambda v, c, k: c * (1 + k * v ** p), x[keep], ratio[keep], p0=(c, k), maxfev=20000)
    off = np.abs(ratio / c - 1) > tolerance
    return dict(constant=float(c), coefficient=float(c * k), exponent=float(p), fitted_exponent=fitted,
                breaks_at=float(x[off][0]) if off.any() else None)


def separating_input(law_a, law_b, candidates):
    """Among candidate inputs, the one at which two rival laws differ most, relative to their size."""
    inputs = np.asarray(candidates, float)
    a, b = law_a(inputs), law_b(inputs)
    spread = np.abs(a - b) / np.maximum(np.abs(a) + np.abs(b), 1e-300)
    best = int(np.argmax(spread))
    return float(inputs[best]), float(spread[best])
