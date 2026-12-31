"""Finite-field composition factors, with a simultaneous change of basis."""

from dataclasses import dataclass
from itertools import product

from arithmetic_models import identity, matinv, matmul
from linear_discovery import hom_equations, nullspace
from representation_models import rank


@dataclass(frozen=True)
class Series:
    basis: tuple  # columns are expressed in the original coordinates
    factors: tuple  # ordered tuples of generator actions on simple subquotients
    split: bool  # simultaneous block diagonalization into these simple factors


def _change(F, generators, P):
    inv = matinv(F, P)
    return tuple(matmul(F, inv, matmul(F, g, P)) for g in generators)


def _extend(F, vectors, candidates, n):
    for v in candidates:
        if len(vectors) == n:
            break
        if rank(F, vectors + [v]) > len(vectors):
            vectors.append(v)


def _sum(F, A, B, cross=None):
    if cross is None:
        cross = ((F.zero,) * len(B),) * len(A)
    return tuple(x + y for x, y in zip(A, cross)) + tuple(
        (F.zero,) * len(A) + x for x in B
    )


def _complement(F, A, B, C):
    # For [[A,C],[0,B]], a complementary graph (Xv,v) needs XB-AX=C.
    h, k = len(A[0]), len(B[0])
    rows = hom_equations(F, B, A)
    for row, c in zip(rows, (x for g in C for r in g for x in r), strict=True):
        row.append(c)
    for v in nullspace(F, rows, h * k + 1):
        if v[-1] != F.zero:
            scale = F.inverse(F.mul((F.p - 1,) + (0,) * (F.n - 1), v[-1]))
            return tuple(
                tuple(F.mul(x, scale) for x in v[i * k : (i + 1) * k]) for i in range(h)
            )
    return None


def composition_series(F, generators, budget=100000):
    """Test cyclic spans of projective points. Exhaustion raises, never certifies.

    Any nonzero submodule contains a line whose cyclic span stays inside it.
    This tests irreducibility over F, without assuming complete reducibility.
    """
    generators = tuple(generators)
    if not generators or not generators[0]:
        raise ValueError("nonempty generators required")
    n = len(generators[0])
    for g in generators:
        if len(g) != n or any(len(r) != n for r in g):
            raise ValueError("inconsistent generators")
        matinv(F, g)

    def visit(gs, n):
        nonlocal budget
        I = identity(F, n)
        if n == 1:
            return Series(I, (gs,), True)
        for j in range(n):
            for digits in product(range(F.p), repeat=(n - j - 1) * F.n):
                if budget <= 0:
                    raise ValueError("cyclic span budget exhausted")
                budget -= 1
                tail = tuple(digits[i : i + F.n] for i in range(0, len(digits), F.n))
                vectors = [(F.zero,) * j + (F.one,) + tail]
                # Iterate a growing queue until the whole orbit span is stable.
                for v in vectors:
                    col = tuple((x,) for x in v)
                    _extend(
                        F,
                        vectors,
                        (tuple(r[0] for r in matmul(F, g, col)) for g in gs),
                        n,
                    )
                    if len(vectors) == n:
                        break
                h = len(vectors)
                if h == n:
                    continue
                _extend(F, vectors, I, n)
                P = tuple(zip(*vectors))
                blocks = _change(F, gs, P)
                A = tuple(tuple(r[:h] for r in g[:h]) for g in blocks)
                B = tuple(tuple(r[h:] for r in g[h:]) for g in blocks)
                C = tuple(tuple(r[h:] for r in g[:h]) for g in blocks)
                X = _complement(F, A, B, C)
                if X is not None:
                    P = matmul(F, P, _sum(F, identity(F, h), identity(F, n - h), X))
                left, right = visit(A, h), visit(B, n - h)
                P = matmul(F, P, _sum(F, left.basis, right.basis))
                split = X is not None and left.split and right.split
                return Series(P, left.factors + right.factors, split)
        return Series(I, (gs,), True)

    result = visit(generators, n)
    for i, g in enumerate(_change(F, generators, result.basis)):
        start = 0
        for actions in result.factors:
            end = start + len(actions[i])
            if (
                tuple(r[start:end] for r in g[start:end]) != actions[i]
                or any(x != F.zero for r in g[start:end] for x in r[:start])
                or (
                    result.split
                    and any(x != F.zero for r in g[start:end] for x in r[end:])
                )
            ):
                raise ArithmeticError("invalid composition certificate")
            start = end
    return result
