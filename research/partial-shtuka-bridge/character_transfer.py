"""Finite Cartan-type character generation and restriction along lattice maps."""

from collections import Counter

from satake_fibres import _finite_cartan, decompose_character


def character(cartan, highest, budget=1000000):
    """Demazure operators for a reduced word of the longest Weyl element."""
    _finite_cartan(cartan)
    if len(highest) != len(cartan) or any(type(a) is not int or a < 0 for a in highest):
        raise ValueError("dominant integral highest weight required")
    rho = (1,) * len(cartan)
    weights = {tuple(highest): 1}
    work = 0
    while max(rho) > 0:
        i = next(i for i, c in enumerate(rho) if c > 0)
        alpha = cartan[i]
        rho = tuple(a - rho[i] * b for a, b in zip(rho, alpha))
        result = Counter()
        for w, m in weights.items():
            n = w[i]
            work += 1 + abs(n + 1)
            if work > budget:
                raise ValueError("Demazure budget")
            # Negative strings exclude both endpoints, with a minus sign.
            for j in range(n + 1) if n >= 0 else range(n + 1, 0):
                result[tuple(a - j * b for a, b in zip(w, alpha))] += (
                    m if n >= 0 else -m
                )
        weights = {w: c for w, c in result.items() if c}
    if not weights or min(weights.values()) < 0 or weights.get(tuple(highest)) != 1:
        raise ArithmeticError("invalid character")
    return weights


def restrict(source, highest, target, mapping, budget=1000000):
    """Restrict a character by a proposed weight map and check recomposition.

    Rows give target Dynkin coordinates as integral functions of source labels.
    Character compatibility alone does not certify a group homomorphism.
    """
    if len(mapping) != len(target) or any(
        len(row) != len(source) or any(type(a) is not int for a in row)
        for row in mapping
    ):
        raise ValueError("invalid weight map")
    pulled = Counter()
    for w, c in character(source, highest, budget).items():
        pulled[tuple(sum(a * b for a, b in zip(w, row)) for row in mapping)] += c
    summands = decompose_character(target, pulled, budget)
    rebuilt = Counter()
    for v, m in summands.items():
        for w, c in character(target, v, budget).items():
            rebuilt[w] += m * c
    if pulled != rebuilt:
        raise ArithmeticError("restriction certificate failed")
    return summands


def satake_polynomial(weights, point, budget=4096):
    """det(1-T rho(s)) at a split unramified parameter, in weight coordinates."""
    from fractions import Fraction

    if (
        not point
        or not all(point)
        or any(type(x) not in (int, Fraction) for x in point)
    ):
        raise ValueError("nonzero rational torus coordinates required")
    if (
        any(type(m) is not int or m < 1 for m in weights.values())
        or sum(weights.values()) > budget
    ):
        raise ValueError("invalid multiplicity or degree budget")
    coefficients = [Fraction(1)]
    for w, m in weights.items():
        if len(w) != len(point) or any(type(a) is not int for a in w):
            raise ValueError("invalid weight")
        value = Fraction(1)
        for t, e in zip(point, w):
            value *= Fraction(t) ** e
        for _ in range(m):
            coefficients = [
                a - value * b for a, b in zip((*coefficients, 0), (0, *coefficients))
            ]
    return tuple(coefficients)
