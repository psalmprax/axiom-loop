"""Conserved quantities of a dynamical system x' = f(x) (workstream W03).

A quantity I is conserved when its derivative along the flow, grad(I) . f, vanishes. For I
in the span of a function library that is a linear condition on the coefficients. Random
points propose a basis of solutions; each proposal is then proved symbolically.
"""
from fractions import Fraction
import itertools

import numpy as np
import sympy as sp

from .verdict import Verdict


def library(variables, degree, extra=()):
    """Monomials of total degree 1 to `degree`, then any extra functions."""
    terms = []
    for total in range(1, degree + 1):
        for powers in itertools.product(range(total + 1), repeat=len(variables)):
            if sum(powers) == total:
                terms.append(sp.Mul(*[v ** p for v, p in zip(variables, powers)]))
    return terms + list(extra)


def along_flow(expr, field, variables):
    return sum(sp.diff(expr, v) * f for v, f in zip(variables, field))


def null_basis(matrix, tol=1e-8):
    """A reduced echelon basis of the null space, so that simple solutions get simple coefficients."""
    matrix = np.atleast_2d(np.asarray(matrix, float))
    norms = np.linalg.norm(matrix, axis=0)
    norms[norms == 0] = 1.0
    _, s, vh = np.linalg.svd(matrix / norms, full_matrices=True)
    rank = int((s > tol * max(s.max(), 1e-300)).sum()) if len(s) else 0
    basis = vh[rank:] / norms                       # undo the column scaling
    pivot = 0
    basis = basis.copy()
    for col in range(basis.shape[1]):
        if pivot == len(basis):
            break
        best = pivot + int(np.argmax(abs(basis[pivot:, col])))
        if abs(basis[best, col]) < 1e-7 * max(abs(basis[best]).max(), 1e-300):
            continue
        basis[[pivot, best]] = basis[[best, pivot]]
        basis[pivot] /= basis[pivot, col]
        for other in range(len(basis)):
            if other != pivot:
                basis[other] -= basis[other, col] * basis[pivot]
        pivot += 1
    return basis[:pivot]


def rational(value, limit=10_000, tol=1e-6):
    """A nearby fraction with a small denominator, or None if there is none."""
    guess = Fraction(float(value)).limit_denominator(limit)
    return sp.Rational(guess.numerator, guess.denominator) if abs(float(guess) - value) <= tol * max(1.0, abs(value)) else None


def invariants(field, variables, degree=2, extra=(), box=(0.5, 2.0), seed=0):
    """Conserved quantities in the span of the library. Returns [(expression, Verdict)]."""
    terms = library(variables, degree, extra)
    rates = [along_flow(g, field, variables) for g in terms]
    evaluate = sp.lambdify(variables, rates, "numpy")
    points = np.random.default_rng(seed).uniform(*box, size=(3 * len(terms) + 8, len(variables)))
    table = np.array([np.broadcast_to(np.asarray(evaluate(*p), float), (len(terms),)) for p in points])
    found = []
    for row in null_basis(table):
        coefficients = [rational(c) for c in row]
        if any(c is None for c in coefficients):
            continue
        expression = sum(c * g for c, g in zip(coefficients, terms) if c != 0)
        if expression == 0:
            continue
        left = sp.simplify(along_flow(expression, field, variables))
        if left == 0:
            found.append((expression, Verdict("proved", "grad(I) . f = 0 symbolically")))
        else:
            check = sp.lambdify(variables, left, "numpy")
            error = float(max(abs(check(*p)) for p in points))
            if error < 1e-8:
                found.append((expression, Verdict("measured", "largest |grad(I) . f| at random points", error)))
    return found


def spans(known, found, variables, box=(0.5, 2.0), seed=1):
    """Is `known` a constant plus a combination of the found invariants?"""
    if not found:
        return False
    points = np.random.default_rng(seed).uniform(*box, size=(4 * len(found) + 12, len(variables)))
    columns = [np.ones(len(points))] + [np.broadcast_to(sp.lambdify(variables, e, "numpy")(*points.T), (len(points),))
                                        for e, _ in found]
    target = np.broadcast_to(sp.lambdify(variables, known, "numpy")(*points.T), (len(points),))
    basis = np.array(columns, float).T
    solution, *_ = np.linalg.lstsq(basis, target, rcond=None)
    return bool(np.linalg.norm(basis @ solution - target) <= 1e-7 * max(np.linalg.norm(target), 1e-300))


def independent(expressions, variables, box=(0.5, 2.0), seed=2):
    """Number of functionally independent quantities: the rank of their gradients at a random point."""
    if not expressions:
        return 0
    jacobian = sp.lambdify(variables, sp.Matrix(expressions).jacobian(variables), "numpy")
    point = np.random.default_rng(seed).uniform(*box, size=len(variables))
    return int(np.linalg.matrix_rank(np.asarray(jacobian(*point), float), tol=1e-8))


def _benchmark():
    x, y, u, w, z = sp.symbols("x y u w z", real=True)
    s, i, r = sp.symbols("S I R", positive=True)
    half, third = sp.Rational(1, 2), sp.Rational(1, 3)
    return [
        dict(name="harmonic oscillator", variables=(x, u), field=(u, -4 * x), degree=2,
             known=[u ** 2 / 2 + 2 * x ** 2]),
        dict(name="free particle", variables=(x, u), field=(u, sp.Integer(0)), degree=1, known=[u]),
        dict(name="isotropic oscillator in the plane", variables=(x, y, u, w), field=(u, w, -x, -y), degree=2,
             known=[(u ** 2 + w ** 2 + x ** 2 + y ** 2) / 2, x * w - y * u, u * w + x * y, (u ** 2 + x ** 2) / 2]),
        dict(name="two bodies joined by a spring", variables=(x, y, u, w), field=(u, w, 3 * (y - x), -3 * (y - x) / 2),
             degree=2, known=[u + 2 * w, u ** 2 / 2 + w ** 2 + 3 * (y - x) ** 2 / 2]),
        dict(name="free rigid body", variables=(x, y, z), field=(-y * z, z * x, -x * y / 3), degree=2,
             known=[(x ** 2 + 2 * y ** 2 + 3 * z ** 2) / 2, x ** 2 + 4 * y ** 2 + 9 * z ** 2]),
        dict(name="predator and prey", variables=(s, i), field=(s * (1 - i), i * (s - 1)), degree=1,
             extra=(sp.log(s), sp.log(i)), known=[s - sp.log(s) + i - sp.log(i)]),
        dict(name="pendulum", variables=(x, u), field=(u, -sp.sin(x)), degree=2, extra=(sp.cos(x), sp.sin(x)),
             known=[u ** 2 / 2 - sp.cos(x)]),
        dict(name="Duffing oscillator", variables=(x, u), field=(u, -x - x ** 3), degree=4,
             known=[u ** 2 / 2 + x ** 2 / 2 + x ** 4 / 4]),
        dict(name="epidemic", variables=(s, i, r), field=(-2 * s * i, 2 * s * i - i, i), degree=1,
             extra=(sp.log(s), sp.log(i), sp.log(r)), known=[s + i + r, r + half * sp.log(s)]),
        dict(name="rotation about an axis", variables=(x, y, z), field=(2 * y - z, -2 * x + 2 * z, x - 2 * y),
             degree=2, known=[x ** 2 + y ** 2 + z ** 2, 2 * x + y + 2 * z]),
        dict(name="charge in a magnetic field", variables=(x, y, u, w), field=(u, w, 2 * w, -2 * u), degree=2,
             known=[u ** 2 + w ** 2, x + w / 2, y - u / 2]),
        dict(name="Henon-Heiles", variables=(x, y, u, w), field=(u, w, -x - 2 * x * y, -y - x ** 2 + y ** 2),
             degree=3, known=[(u ** 2 + w ** 2 + x ** 2 + y ** 2) / 2 + x ** 2 * y - third * y ** 3]),
        dict(name="quartic central force", variables=(x, y, u, w),
             field=(u, w, -x * (x ** 2 + y ** 2), -y * (x ** 2 + y ** 2)), degree=4,
             known=[(u ** 2 + w ** 2) / 2 + (x ** 2 + y ** 2) ** 2 / 4, x * w - y * u]),
    ]


def benchmark():
    """Recover the known invariants of thirteen textbook systems. Returns per-system rows and the rate."""
    rows = []
    for case in _benchmark():
        found = invariants(case["field"], case["variables"], case["degree"], case.get("extra", ()))
        hit = [spans(k, found, case["variables"]) for k in case["known"]]
        rows.append(dict(system=case["name"], known=len(hit), recovered=sum(hit), found=len(found),
                         proved=sum(v.status == "proved" for _, v in found),
                         independent=independent([e for e, _ in found], case["variables"])))
    known, recovered = sum(r["known"] for r in rows), sum(r["recovered"] for r in rows)
    return dict(systems=rows, known=known, recovered=recovered, rate=recovered / known)
