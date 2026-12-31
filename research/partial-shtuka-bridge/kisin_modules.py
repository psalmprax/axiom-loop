"""Finite-height Frobenius modules on Eisenstein Breuil–Kisin prisms.

Work with integral polynomial presentations over Z_p[[u]], monic Eisenstein E and
sigma(u)=u^p. Certificates are checked as identities of rational functions.
"""

import itertools
from dataclasses import dataclass
from fractions import Fraction

from finite_hecke_general import prime
from sympy import (
    QQ,
    ImmutableMatrix,
    Poly,
    cancel,
    eye,
    fraction,
    kronecker_product,
    symbols,
)
from sympy.matrices.normalforms import smith_normal_form

u = symbols("u")


def _slopes(coefficients, p):
    """Lower polygon for det(1-T F), using exact rational slopes."""
    hull = []
    for i, c in enumerate(coefficients):
        if not c:
            continue
        v = 0
        while c % p == 0:
            c //= p
            v += 1
        while len(hull) > 1:
            (a, b), (j, k) = hull[-2:]
            if (k - b) * (i - j) < (v - k) * (j - a):
                break
            hull.pop()
        hull.append((i, v))
    return tuple(
        s
        for (a, b), (i, v) in itertools.pairwise(hull)
        for s in [Fraction(v - b, i - a)] * (i - a)
    )


def _order(f, divisor):
    poly = Poly(f, u, domain=QQ)
    if poly.is_zero:
        raise ValueError("singular Frobenius")
    order = 0
    divisor = Poly(divisor, u, domain=QQ)
    while poly.rem(divisor).is_zero:
        poly = poly.exquo(divisor)
        order += 1
    return order


def _matrix(entries):
    A = ImmutableMatrix(entries)
    if not 1 <= A.rows <= 8 or A.rows != A.cols:
        raise ValueError("expected rank 1 through 8")
    if any(
        not x.is_polynomial(u)
        or any(c.is_Integer is not True for c in Poly(x, u).all_coeffs())
        for x in A
    ):
        raise ValueError("integer polynomial entries required")
    return A


@dataclass(frozen=True)
class Certificate:
    elementary: tuple
    slopes: tuple
    inverse_after_scaling: ImmutableMatrix


@dataclass(frozen=True)
class Kisin:
    p: int
    matrix: ImmutableMatrix
    E: object = None

    def __post_init__(self):
        if type(self.p) is not int or not prime(self.p):
            raise ValueError("prime required")
        f = Poly(u - self.p if self.E is None else self.E, u)
        if (
            f.degree() < 1
            or f.LC() != 1
            or f.domain.is_ZZ is not True
            or any(c % self.p for c in f.all_coeffs()[1:])
            or f.TC() % (self.p**2) == 0
        ):
            raise ValueError("monic Eisenstein polynomial required")
        object.__setattr__(self, "E", f.as_expr())
        object.__setattr__(self, "matrix", _matrix(self.matrix))

    def pullback(self, degree):
        """Finite free morphism u -> v^degree, renaming v back to u."""
        if type(degree) is not int or not 1 <= degree <= 32:
            raise ValueError("cover degree must be between 1 and 32")
        return Kisin(self.p, self.matrix.subs(u, u**degree), self.E.subs(u, u**degree))

    def certify(self, max_height):
        """Check integral E^h times inverse, plus the E-adic elementary divisors."""
        if type(max_height) is not int or max_height < 0:
            raise ValueError("nonnegative height required")
        A, p = self.matrix, self.p
        if not A.det():
            raise ValueError("singular Frobenius")
        D = smith_normal_form(A, domain=QQ.poly_ring(u))
        elementary = tuple(_order(d, self.E) for d in D.diagonal())
        h = max(elementary)
        if h > max_height:
            raise ValueError("height bound exceeded")
        scale = self.E**h
        B = (scale * A.inv()).applyfunc(cancel)
        # E-adic orders alone miss vertical factors such as p. A denominator
        # with unit constant term is invertible in Z_p[[u]].
        for value in B:
            numerator, denominator = fraction(value)
            if (
                any(c.is_Integer is not True for c in Poly(numerator, u).all_coeffs())
                or denominator.subs(u, 0) % p == 0
            ):
                raise ValueError("inverse lacks integral unit denominator")
        for product in (A * B, B * A):
            if (product - scale * eye(A.rows)).applyfunc(
                cancel
            ).is_zero_matrix is not True:
                raise ArithmeticError("invalid inverse witness")
        special = A.subs(u, 0)
        slopes = _slopes(special.charpoly().all_coeffs(), p)
        if len(slopes) != A.rows or sum(slopes) != sum(elementary):
            raise ArithmeticError("inconsistent determinant valuation")
        return Certificate(elementary, slopes, ImmutableMatrix(B))

    def gauge(self, G):
        """Polynomial unimodular basis change G^-1 A sigma(G)."""
        G = _matrix(G)
        if G.shape != self.matrix.shape or G.det() not in (-1, 1):
            raise ValueError("unimodular polynomial basis required")
        if self.p > 1024 and G.has(u):
            raise ValueError("substitution budget")
        right = self.matrix * G.subs(u, u**self.p)
        transformed = (G.inv() * right).applyfunc(cancel)
        if (G * transformed - right).applyfunc(cancel).is_zero_matrix is not True:
            raise ArithmeticError("failed semilinear gauge identity")
        return Kisin(self.p, transformed, self.E)

    def tensor(self, other):
        if (
            self.p != other.p
            or self.E != other.E
            or self.matrix.rows * other.matrix.rows > 8
        ):
            raise ValueError("incompatible prism or rank budget")
        return Kisin(self.p, kronecker_product(self.matrix, other.matrix), self.E)

    def fibre(self, k):
        """Specialize u to zero and reduce the integral matrix modulo p^k."""
        if type(k) is not int or k < 1:
            raise ValueError("positive precision required")
        return self.matrix.subs(u, 0).applyfunc(lambda x: x % self.p**k)
