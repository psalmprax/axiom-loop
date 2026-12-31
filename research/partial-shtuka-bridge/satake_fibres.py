"""GL_n minuscule convolution by finite lattice flags and Weyl characters.

A flag in a module of Jordan type lambda models intermediate lattices
between two fixed endpoints. Keep the entire cell-count polynomial.
"""

from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, pairwise
from math import comb

from sympy import Matrix, diag


def _finite_cartan(A):
    """Row i is simple root i in fundamental weight coordinates."""
    n = len(A)
    if not n or any(len(row) != n for row in A):
        raise ValueError("square Cartan matrix required")
    if any(
        type(x) is not int or (x != 2 if i == j else x > 0)
        for i, row in enumerate(A)
        for j, x in enumerate(row)
    ):
        raise ValueError("invalid Cartan entries")
    scales = [None] * n
    for start in range(n):
        if scales[start] is not None:
            continue
        scales[start] = Fraction(1)
        queue = [start]
        for i in queue:
            for j, a in enumerate(A[i]):
                if not a:
                    continue
                if not A[j][i]:
                    raise ValueError("asymmetric zero")
                d = scales[i] * a / A[j][i]
                if scales[j] is None:
                    scales[j] = d
                    queue.append(j)
                if scales[j] != d:
                    raise ValueError("not symmetrizable")
    if (diag(*scales) * Matrix(A)).is_positive_definite is not True:
        raise ValueError("finite Cartan type required")


def decompose_character(cartan, weights, budget=1000000):
    """Extract highest-weight multiplicities from a Weyl-invariant character.

    Inputs are Dynkin labels for the simply connected semisimple type.
    Reject virtual characters with negative highest multiplicities.
    """
    _finite_cartan(cartan)
    n = len(cartan)

    def reflect(w, i):
        return tuple(x - w[i] * a for x, a in zip(w, cartan[i]))

    if len(weights) > budget:
        raise ValueError("weight budget")
    for w, c in weights.items():
        if (
            len(w) != n
            or any(type(x) is not int for x in w)
            or type(c) is not int
            or c <= 0
        ):
            raise ValueError("invalid weight data")
        if any(weights.get(reflect(w, i)) != c for i in range(n)):
            raise ValueError("character is not Weyl invariant")
    if not weights:
        return {}
    rho = (1,) * n
    orbit = [rho]
    signs = {rho: 1}
    for w in orbit:
        for i in range(n):
            u = reflect(w, i)
            if u not in signs:
                if (len(orbit) + 1) * len(weights) > budget:
                    raise ValueError("Weyl orbit budget")
                signs[u] = -signs[w]
                orbit.append(u)
    out = Counter()
    for w, c in weights.items():
        for v, s in signs.items():
            label = tuple(a + b - 1 for a, b in zip(w, v))
            if min(label) >= 0:
                out[label] += s * c
    if any(c < 0 for c in out.values()):
        raise ValueError("negative highest multiplicity")
    return dict(+out)


def _validate(rank, steps, budget):
    if (
        type(rank) is not int
        or not 2 <= rank <= 32
        or not 1 <= len(steps) <= 64
        or any(type(r) is not int or not 1 <= r <= rank for r in steps)
    ):
        raise ValueError("invalid minuscule sequence")
    if any(comb(rank, r) > budget for r in steps):
        raise ValueError("step budget")


def exterior_tensor(rank, steps, budget=1000000):
    """Character of a product of exterior powers. Restore the GL central weight."""
    _validate(rank, steps, budget)
    weights = Counter({(0,) * rank: 1})
    for r in steps:
        if len(weights) * comb(rank, r) > budget:
            raise ValueError("tensor character budget")
        new = Counter()
        for subset in combinations(range(rank), r):
            for w, c in weights.items():
                new[tuple(a + int(i in subset) for i, a in enumerate(w))] += c
        weights = new
    A = tuple(
        tuple(2 if i == j else -int(abs(i - j) == 1) for i in range(rank - 1))
        for j in range(rank - 1)
    )
    labels = {tuple(x - y for x, y in pairwise(w)): c for w, c in weights.items()}
    result = {}
    for label, c in decompose_character(A, labels, budget).items():
        shape = tuple(sum(label[i:]) for i in range(rank))
        shift, rem = divmod(sum(steps) - sum(shape), rank)
        if rem or shift < 0:
            raise ArithmeticError("inconsistent central weight")
        result[tuple(x + shift for x in shape if x + shift)] = c
    return result


def flag_polynomial(shape, steps, budget=1000000):
    """Return counts in ascending powers of field size, with () for empty fibre.

    For a quotient killed by t, the submodule contains tM. Descending block
    lengths allow an echelon pivot to absorb all later free entries by a
    module automorphism. Nonpivot blocks lose one box.
    """
    shape, steps = tuple(shape), tuple(steps)
    if (
        not shape
        or len(steps) > 64
        or not steps
        or sum(shape) != sum(steps)
        or any(type(x) is not int or x <= 0 for x in shape + steps)
        or tuple(sorted(shape, reverse=True)) != shape
    ):
        raise ValueError("invalid partition or quotient sizes")

    @lru_cache(None)
    def visit(blocks, k):
        nonlocal budget
        if not k:
            return (1,) if not blocks else ()
        n = len(blocks)
        r = steps[k - 1]
        if r > n:
            return ()
        budget -= comb(n, r)
        if budget < 0:
            raise ValueError("cell budget")
        out = []
        for pivots in combinations(range(n), n - r):
            free = sum(r + i - j for i, j in enumerate(pivots))
            smaller = tuple(
                sorted(
                    (
                        b - int(i not in pivots)
                        for i, b in enumerate(blocks)
                        if b > 1 or i in pivots
                    ),
                    reverse=True,
                )
            )
            tail = visit(smaller, k - 1)
            if tail:
                out.extend([0] * (free + len(tail) - len(out)))
                for i, c in enumerate(tail):
                    out[free + i] += c
        return tuple(out)

    return visit(shape, len(steps))


def compare_satake(rank, steps, budget=1000000):
    """Compare every possible endpoint, including missing summands."""
    _validate(rank, steps, budget)
    expected = exterior_tensor(rank, steps, budget)

    def partitions(size, slots, bound):
        if not size:
            yield ()
        elif slots:
            for i in range(min(size, bound), 0, -1):
                if size - i <= (slots - 1) * i:
                    for tail in partitions(size - i, slots - 1, i):
                        yield (i,) + tail

    observed = {}
    for i, shape in enumerate(partitions(sum(steps), rank, len(steps))):
        if i >= budget:
            raise ValueError("endpoint budget")
        poly = flag_polynomial(shape, steps, budget)
        if poly:
            degree = sum(i * x for i, x in enumerate(shape)) - sum(
                r * (r - 1) // 2 for r in steps
            )
            if len(poly) != degree + 1:
                raise ArithmeticError(f"unexpected fibre dimension at {shape}")
            observed[shape] = poly[-1]
    if observed != expected:
        raise ArithmeticError(f"multiplicities disagree: {observed} vs {expected}")
    return observed
