"""Symmetries of a dynamical system x' = f(x) (workstream W04).

A matrix G generates a symmetry when the flow of x' = G x maps solutions to solutions:
J(x) G x - G f(x) = 0 for all x, with J the Jacobian of f. With a rescaling of time the
right-hand side becomes rate * f(x). Both are linear in the unknowns, so the method is
the one used for invariants: propose from random points, then prove symbolically.
"""
import numpy as np
import sympy as sp

from .invariants import null_basis, rational
from .verdict import Verdict


def symmetries(field, variables, diagonal=False, rescale_time=False, box=(0.5, 2.0), seed=0):
    """Generators G (and the time rate, if asked for). Returns [(G, rate, Verdict)]."""
    n = len(variables)
    f = sp.Matrix(field)
    jac = f.jacobian(variables)
    f_at, jac_at = sp.lambdify(variables, f, "numpy"), sp.lambdify(variables, jac, "numpy")
    slots = [(j, j) for j in range(n)] if diagonal else [(j, col) for j in range(n) for col in range(n)]
    rows = []
    for point in np.random.default_rng(seed).uniform(*box, size=(len(slots) + 6, n)):
        fx, jx = np.asarray(f_at(*point), float).ravel(), np.asarray(jac_at(*point), float)
        for i in range(n):
            row = [jx[i, j] * point[col] - (fx[col] if i == j else 0.0) for j, col in slots]
            rows.append(row + ([-fx[i]] if rescale_time else []))
    found = []
    x = sp.Matrix(variables)
    for solution in null_basis(rows):
        values = [rational(c) for c in solution]
        if any(v is None for v in values):
            continue
        g = sp.zeros(n, n)
        for (j, col), value in zip(slots, values):
            g[j, col] = value
        rate = values[-1] if rescale_time else sp.Integer(0)
        left = (jac * g * x - g * f - rate * f).applyfunc(sp.simplify)
        if left == sp.zeros(n, 1):
            found.append((g, rate, Verdict("proved", "J G x - G f = rate f symbolically")))
    return found


def conserved_quantity(generator, hamiltonian, positions, momenta):
    """Noether's pairing for a linear canonical symmetry: the quadratic I with x' = G x as its flow.

    Returns (I, Verdict), or (None, refuted) if G is not canonical or I does not commute with H."""
    n = len(positions)
    z = sp.Matrix([*positions, *momenta])
    j = sp.Matrix(sp.BlockMatrix([[sp.zeros(n, n), sp.eye(n)], [-sp.eye(n), sp.zeros(n, n)]]))
    form = -j * sp.Matrix(generator)
    if form != form.T:
        return None, Verdict("refuted", "the generator is not canonical: -J G is not symmetric")
    quantity = sp.expand((z.T * form * z)[0] / 2)
    gradient = lambda h: sp.Matrix([sp.diff(h, v) for v in z])
    bracket = sp.simplify((gradient(quantity).T * j * gradient(hamiltonian))[0])
    if bracket != 0:
        return None, Verdict("refuted", "the Poisson bracket with H does not vanish", witness=bracket)
    return quantity, Verdict("proved", "Poisson bracket {I, H} = 0 symbolically")
