"""Exact spectral certificates and finite discovery for type A Hecke operators."""

from fractions import Fraction
from itertools import permutations
from math import factorial

from extension_fields import hecke_generator
from sympy import Matrix, eye, simplify, zeros


def project(v, i, q):
    """Sparse rational q and -1 eigencomponents for a simple generator."""
    if type(q) is not int or q < 1 or not v:
        raise ValueError("positive parameter and nonempty input required")
    n = len(next(iter(v)))
    if not 0 <= i < n - 1 or any(sorted(w) != list(range(n)) for w in v):
        raise ValueError("invalid permutation or generator")
    tv = hecke_generator(v, i, q)
    positive, negative = {}, {}
    for w in v.keys() | tv.keys():
        a = Fraction(v.get(w, 0) + tv.get(w, 0), q + 1)
        b = v.get(w, 0) - a
        if a:
            positive[w] = a
        if b:
            negative[w] = b
    return positive, negative


def spectrum(weights, q, budget=24):
    """Regular representation of sum_i weights[i] T_i. Return spectral projectors.

    The basis is lexicographic. Require a complete, exactly checked resolution.
    """
    n = len(weights) + 1
    if n < 2 or type(q) is not int or q < 1 or any(type(c) is not int for c in weights):
        raise ValueError("integer weights and positive integer q required")
    if factorial(n) > budget:
        raise ValueError("regular representation budget exceeded")
    index = {p: i for i, p in enumerate(permutations(range(n)))}
    H = zeros(len(index))
    for w, j in index.items():
        for i, c in enumerate(weights):
            for u, a in hecke_generator({w: c}, i, q).items():
                H[index[u], j] += a
    I = eye(H.rows)
    result = {}
    eigenvalues = H.eigenvals()
    for a, m in eigenvalues.items():
        P = I
        for b in eigenvalues:
            if b != a:
                P = P * (H - b * I) / (a - b)
        P = P.applyfunc(simplify)
        if (
            simplify(P.trace() - m) != 0
            or not (H * P - a * P).applyfunc(simplify).is_zero_matrix
            or not (P * P - P).applyfunc(simplify).is_zero_matrix
        ):
            raise ArithmeticError("unverified spectral projector")
        result[a] = P
    if not (sum(result.values(), zeros(H.rows)) - I).applyfunc(simplify).is_zero_matrix:
        raise ArithmeticError("incomplete resolution")
    return H, result


def relation_residual(operator, coefficients):
    """Evaluate the low-to-high monic polynomial on a held-out matrix."""
    A = Matrix(operator)
    if A.rows != A.cols or not A.rows:
        raise ValueError("nonempty square operator required")
    I = eye(A.rows)
    value = I
    for c in reversed(coefficients):
        value = A * value + c * I
    return value


def discover_relation(operators, max_degree=6):
    """Find the least-degree common monic annihilator by exact dependence."""
    matrices = tuple(map(Matrix, operators))
    if not matrices or any(
        A.rows != A.cols or not A.rows or any(x.is_Rational is not True for x in A)
        for A in matrices
    ):
        raise ValueError("nonempty rational square operators required")
    powers = [eye(A.rows) for A in matrices]
    columns = []
    for degree in range(max_degree + 1):
        columns.append(Matrix([x for power in powers for x in power]))
        kernel = Matrix.hstack(*columns).nullspace()
        if kernel:
            v = kernel[0]
            return tuple(x / v[-1] for x in v[:-1])
        powers = [A * B for A, B in zip(matrices, powers)]
    raise ValueError("no relation within degree bound")
