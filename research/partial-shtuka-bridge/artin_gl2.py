"""Dihedral weight-one examples with prime conductor and class number three.

The arithmetic path uses a monic cubic and the standard S3 representation.
The automorphic path needs only a discriminant and counts binary quadratic forms.
"""

from functools import lru_cache
from itertools import permutations
from math import isqrt

from finite_hecke_general import prime
from quadratic_correspondence import Local
from sympy import Matrix, Poly, Rational, eye, ones, symbols, zeros

# Nonleading polynomial coefficients in descending order, indexed by conductor.
# N. Ng, Limiting distributions and zeros of Artin L-functions, section 4.3.
CUBICS = {
    23: (0, -1, -1),
    31: (0, 1, -1),
    59: (0, 2, -1),
    83: (-1, 1, -2),
    107: (-1, 3, -2),
    139: (1, 1, -2),
    211: (0, -2, -3),
    283: (0, 4, -1),
}


def _bound(limit):
    if type(limit) is not int or not 1 <= limit <= 10000:
        raise ValueError("coefficient limit must be in [1,10000]")


def reduced_forms(d):
    """Primitive reduced forms of discriminant -d for prime d = 3 mod 4."""
    if type(d) is not int or d > 100000 or d % 4 != 3 or not prime(d):
        raise ValueError("bounded prime discriminant required")
    result = []
    for a in range(1, isqrt(d // 3) + 1):
        for b in range(-a, a + 1):
            c, rem = divmod(b * b + d, 4 * a)
            if rem or a > c or (b < 0 and (abs(b) == a or a == c)):
                continue
            result.append((a, b, c))
    if len(result) != 3:
        raise ValueError("class number three required")
    return tuple(result)


@lru_cache(maxsize=64)
def conductor(cubic):
    if len(cubic) != 3 or any(type(c) is not int for c in cubic):
        raise ValueError("expected three integer coefficients")
    x = symbols("x")
    f = Poly.from_list([1, *cubic], x)
    if not f.is_irreducible:
        raise ValueError("reducible cubic")
    d = -int(f.discriminant())
    if d > 100000 or d % 4 != 3 or not prime(d):
        raise ValueError("negative odd prime discriminant required")
    return d


def theta_coefficients(d, limit):
    """Half the difference of the principal and a nonprincipal theta series."""
    _bound(limit)
    principal, other, _ = reduced_forms(d)
    counts = [0] * (limit + 1)
    for sign, (a, b, c) in ((1, principal), (-1, other)):
        # 4aQ=(2ax+by)^2 + d y^2, so the search rectangle is exhaustive.
        ymax = isqrt(4 * a * limit // d)
        for y in range(-ymax, ymax + 1):
            m = isqrt(4 * a * limit - d * y * y)
            for x in range(-((m + b * y) // (2 * a)), (m - b * y) // (2 * a) + 1):
                counts[a * x * x + b * x * y + c * y * y] += sign
    if counts[0] or any(v % 2 for v in counts):
        raise ArithmeticError("nonintegral theta difference")
    return tuple(v // 2 for v in counts[1:])


def standard_action(perm):
    """Realize the Artin summand cut out by 1 - J/3 on three embeddings."""
    if sorted(perm) != [0, 1, 2]:
        raise ValueError("invalid permutation")
    projector = eye(3) - ones(3) / 3
    basis = Matrix([[1, 0], [0, 1], [-1, -1]])
    action = eye(3)[:, list(perm)]
    restricted = (action * basis)[:2, :]
    if projector * basis != basis or basis * restricted != action * basis:
        raise ArithmeticError("inconsistent Artin projector")
    return restricted


def tensor_stabilizer():
    """Recover the rational stabilizer of the trace pairing and cubic on sum x_i=0.

    On the plane (x,y,-x-y), the cubic is -3xy(x+y). An automorphism
    permutes its three zero lines, so its projective action determines it
    up to scale. The quadratic pairing permits only the two signs.
    """
    x, y = symbols("x y")
    v = Matrix([x, y])

    def forms(w):
        a, b = w
        return ((a * a + a * b + b * b).expand(), (a * b * (a + b)).expand())

    lines = (Matrix([1, 0]), Matrix([0, 1]), Matrix([1, -1]))
    group = []
    for a, b, c in permutations(lines):
        # The third image a - t b must lie on c.
        t = Rational(Matrix.hstack(a, c).det(), Matrix.hstack(b, c).det())
        A = Matrix.hstack(a, t * b)
        for sign in (-1, 1):
            if forms(sign * A * v) == forms(v):
                group.append(sign * A)
    return tuple(group)


def artin_local(cubic, p):
    d = conductor(cubic)
    if type(p) is not int or p > 100000 or not prime(p):
        raise ValueError("bounded prime place required")
    a, b, c = cubic
    roots = sum((((r + a) * r + b) * r + c) % p == 0 for r in range(p))
    swap = standard_action((1, 0, 2))
    if p == d:
        # Simple ramification: inertia is a transposition and the quotient
        # of its normalizer by inertia is trivial. Choose the identity lift.
        if roots != 2:
            raise ArithmeticError("unexpected ramification")
        return Local(p, eye(2), swap, zeros(2))
    phi = {0: standard_action((1, 2, 0)), 1: swap, 3: eye(2)}[roots]
    return Local(p, phi, eye(2), zeros(2))


def artin_coefficients(cubic, limit):
    """Expand the Artin Euler product, respecting the ramified factor."""
    _bound(limit)
    conductor(cubic)
    out = [0, 1] + [0] * (limit - 1)
    for p in range(2, limit + 1):
        if not prime(p):
            continue
        factor = artin_local(cubic, p).polynomial()
        for n in range(p, limit + 1, p):
            out[n] = -sum(
                c * out[n // p**i] for i, c in enumerate(factor[1:], 1) if n % p**i == 0
            )
    return tuple(out[1:])


def match_forms(cubic, levels, training, limit):
    """Select by prefix, then return all held-out discrepancies for each match."""
    _bound(limit)
    if type(training) is not int or not 1 <= training < limit:
        raise ValueError("distinct training and holdout ranges required")
    observed = artin_coefficients(cubic, limit)
    matches = {}
    for d in levels:
        predicted = theta_coefficients(d, limit)
        if observed[:training] == predicted[:training]:
            matches[d] = tuple(
                i + 1 for i in range(training, limit) if observed[i] != predicted[i]
            )
    return matches


def artin_projectors(power):
    """Rational isotypic projectors on tensor powers of the standard Artin motive.

    Apply character idempotents for the group recovered from invariant tensors.
    Return the actual maps as matrices, retaining multiplicity spaces.
    """
    from sympy import kronecker_product

    if type(power) is not int or not 1 <= power <= 5:
        raise ValueError("tensor-power budget")
    n = 2**power
    group = tensor_stabilizer()
    projectors = {key: zeros(n) for key in ("unit", "sign", "standard")}
    for g in group:
        action = g
        for _ in range(power - 1):
            action = kronecker_product(action, g)
        projectors["unit"] += action
        projectors["sign"] += g.det() * action
        projectors["standard"] += 2 * g.trace() * action
    result = {name: P / len(group) for name, P in projectors.items()}
    if sum(result.values(), zeros(n)) != eye(n) or any(
        a * b != (a if i == j else zeros(n))
        for i, a in result.items()
        for j, b in result.items()
    ):
        raise ArithmeticError("invalid isotypic decomposition")
    return result
