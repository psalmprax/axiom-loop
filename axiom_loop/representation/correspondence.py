"""When are two descriptions the same system? (workstream W20)

For linear systems x' = A x and y' = B y the answer is exact: they are the same up to a
change of variables y = T x when T A = B T has an invertible solution, optionally after
rescaling time. `legendre` moves between the Lagrangian and Hamiltonian descriptions and
proves that both give the same motion. `relation` sorts a pair of laws into the roadmap's
five cases, from identical to competing.
"""
import itertools

import numpy as np
import sympy as sp

from . import validity
from .verdict import Verdict

RELATIONS = ("identical", "equal after a change of variables", "equal in a limit",
             "indistinguishable on these measurements", "competing")


def relation(a, b, variable, maps=None, small=None, interval=None, tolerance=0.01, inputs=None, noise=None, sigmas=3.0):
    """Which of five relations holds between two laws y = a(x) and y = b(x)?

    1 identical                                  the difference simplifies to zero
    2 equal after a change of variables          b(phi(x)) = a(x) for one of the supplied maps phi
    3 equal in a limit                           a / b tends to 1 as `small` tends to 0
    4 indistinguishable on these measurements    all measured inputs together separate them by less than `sigmas`
    5 competing                                  the measurements can tell them apart

    Cases 4 and 5 need the measured inputs and the noise of one measurement, in the units of y.
    Without them two laws that differ are reported as "different", with no number. The separation
    is sqrt(sum((a - b)^2)) / noise: how many standard deviations apart the two laws put the data.
    Returns a dict with the number, the relation, a Verdict and what was computed on the way."""
    if sp.simplify(a - b) == 0:
        return dict(number=1, relation=RELATIONS[0], verdict=Verdict("proved", "the difference simplifies to zero"))
    for name, phi in (maps or {}).items():
        if sp.simplify(b.subs(variable, phi) - a) == 0:
            return dict(number=2, relation=RELATIONS[1], map=name,
                        verdict=Verdict("proved", f"b with {variable} replaced by {name} equals a symbolically"))
    seen = {}
    if inputs is not None and noise:
        points = np.asarray(inputs, float)
        gap = np.abs(sp.lambdify(variable, a, "numpy")(points) - sp.lambdify(variable, b, "numpy")(points))
        seen = dict(measurements=len(points), separation=float(np.sqrt((gap ** 2).sum()) / noise),
                    most_telling_input=float(points[int(np.argmax(gap))]))
    limit = sp.limit(a / b, small, 0) if small is not None else None
    if limit is not None and limit.is_number and abs(float(limit) - 1) < 1e-9:
        exact = limit == 1                               # a decimal constant in a law makes the limit a decimal too
        out = dict(number=3, relation=RELATIONS[2], **seen,
                   verdict=Verdict("proved" if exact else "measured",
                                   f"the ratio of the two laws tends to 1 as {small} tends to 0", abs(float(limit) - 1)))
        if interval is not None:
            try:
                out["parts_at"] = validity.boundary(a, b, small, tolerance, *interval)
            except ValueError:
                out["parts_at"] = None
        if seen:
            out["told_apart_by_these_measurements"] = seen["separation"] >= sigmas
        return out
    if not seen:
        return dict(number=None, relation="different",
                    verdict=Verdict("refuted", "the laws differ; whether they can be told apart needs measurements"))
    apart = seen["separation"] >= sigmas
    scope = f"separation of the two laws over {seen['measurements']} measurements, in standard deviations"
    return dict(number=5 if apart else 4, relation=RELATIONS[4 if apart else 3], **seen,
                verdict=Verdict("measured", scope, seen["separation"]))


def conjugacy(a, b, rescale=False):
    """An invertible T with T A = s B T, exact over the rationals. Returns (T, s, Verdict)."""
    a, b = sp.Matrix(a), sp.Matrix(b)
    n = a.shape[0]
    if a.shape != b.shape or a.shape != (n, n):
        return None, None, Verdict("refuted", "different sizes")
    scale = sp.Integer(1)
    if rescale:
        lam = sp.Symbol("lambda")
        pa, pb = a.charpoly(lam).all_coeffs(), b.charpoly(lam).all_coeffs()
        # charpoly(s B) has coefficients s^k times those of B; the first nonzero pair fixes s.
        ratios = [sp.root(x / y, k) for k, (x, y) in enumerate(zip(pa, pb)) if k and x != 0 and y != 0 and x / y > 0]
        if ratios:
            scale = sp.nsimplify(ratios[0])
    target = scale * b
    lam = sp.Symbol("lambda")
    if sp.expand(a.charpoly(lam).as_expr() - target.charpoly(lam).as_expr()) != 0:
        return None, scale, Verdict("refuted", "the two systems have different characteristic polynomials",
                                    witness=(a.charpoly(lam).as_expr(), target.charpoly(lam).as_expr()))
    system = sp.kronecker_product(a.T, sp.eye(n)) - sp.kronecker_product(sp.eye(n), target)
    basis = system.nullspace()
    for weights in itertools.islice(itertools.product((1, 0, -1, 2, -2), repeat=len(basis)), 3000):
        if not any(weights):
            continue
        vector = sum((w * v for w, v in zip(weights, basis)), sp.zeros(n * n, 1))
        t = sp.Matrix(n, n, lambda i, j: vector[j * n + i])
        if t.det() != 0:
            if sp.simplify(t * a - target * t) != sp.zeros(n, n):
                raise AssertionError("solver returned a wrong intertwiner")
            return t, scale, Verdict("proved", "T A = s B T exactly, with T invertible")
    return None, scale, Verdict("refuted", "same spectrum, but no invertible change of variables exists")


def legendre(lagrangian, q, v):
    """The Hamiltonian for a Lagrangian L(q, v), with a proof that both give the same motion.

    Returns (H, p symbol, Verdict)."""
    p = sp.Symbol("p", real=True)
    momentum = sp.diff(lagrangian, v)
    speeds = sp.solve(sp.Eq(momentum, p), v)
    if len(speeds) != 1:
        return None, p, Verdict("refuted", "the momentum does not determine the velocity uniquely")
    speed = speeds[0]
    hamiltonian = sp.simplify((p * v - lagrangian).subs(v, speed))
    same_speed = sp.simplify(sp.diff(hamiltonian, p).subs(p, momentum) - v)
    same_force = sp.simplify(-sp.diff(hamiltonian, q).subs(p, momentum) - sp.diff(lagrangian, q))
    if same_speed == 0 and same_force == 0:
        return hamiltonian, p, Verdict("proved", "Hamilton's equations reproduce the Euler-Lagrange equation")
    return hamiltonian, p, Verdict("refuted", "the two formulations disagree", witness=(same_speed, same_force))


def oscillator(inertia, damping, stiffness):
    """First-order form of inertia * x'' + damping * x' + stiffness * x = 0 in (x, x')."""
    return sp.Matrix([[0, 1], [-sp.Rational(stiffness) / inertia, -sp.Rational(damping) / inertia]])
