"""Effective descent for polynomial frames on finite free power covers.

Use the actual overlap rings, including nilpotents in special fibres. We
only accept descents with a polynomial unimodular normalized frame.
"""

from dataclasses import dataclass

from kisin_modules import Kisin, _matrix, u
from sympy import ImmutableMatrix, Poly, eye, symbols

x, y, z = symbols("x y z")


@dataclass(frozen=True)
class Descent:
    base: Kisin
    frame: ImmutableMatrix
    degree: int


def _reduce(A, d):
    """Normal form in Z[x,y,z]/(y^d-x^d,z^d-x^d), using x as free variable."""

    def reduce_entry(f):
        out = 0
        for (i, j, k), c in Poly(f, x, y, z).terms():
            if c.is_Integer is not True:
                raise ValueError("integral overlap coefficients required")
            out += c * x ** (i + d * (j // d + k // d)) * y ** (j % d) * z ** (k % d)
        return out.expand()

    return A.applyfunc(reduce_entry)


def transition(frame):
    """Map the y-frame to the x-frame on the double overlap."""
    G = _matrix(frame)
    if G.det() not in (-1, 1):
        raise ValueError("unimodular frame required")
    return G.subs(u, x).inv() * G.subs(u, y)


def descend(cover, degree, glue, max_height):
    """Reconstruct the base matrix using only the cover and a transition.

    For T(x,y)T(y,z)=T(x,z), applying the base-linear projection onto
    powers of x divisible by d yields G(y)T(y,z)=G(z). The projection is
    not evaluation at zero, and requires no division by the cover degree.
    """
    if type(degree) is not int or not 2 <= degree <= 32 or cover.p > 1024:
        raise ValueError("invalid cover degree or Frobenius budget")
    d = degree

    def down(f):
        terms = Poly(f, u).terms()
        if any(i % d for (i,), c in terms if c):
            raise ValueError("does not descend through this power cover")
        return sum(c * u ** (i // d) for (i,), c in terms)

    base_E = down(cover.E)
    cover.certify(max_height)
    T = ImmutableMatrix(glue)
    if T.shape != cover.matrix.shape or T.free_symbols - {x, y}:
        raise ValueError("invalid transition")
    T = _reduce(T, d)

    def require_zero(A, reason):
        if _reduce(A, d).is_zero_matrix is not True:
            raise ValueError(reason)

    require_zero(T.subs(y, x) - eye(T.rows), "diagonal mismatch")
    require_zero(T * T.xreplace({x: y, y: z}) - T.subs(y, z), "triple cocycle mismatch")
    A = cover.matrix
    sigma = T.xreplace({x: x**cover.p, y: y**cover.p})
    require_zero(A.subs(u, x) * sigma - T * A.subs(u, y), "Frobenius mismatch")

    def project(f):
        return sum(
            c * u ** (i + j) for (i, j), c in Poly(f, x, y).terms() if i % d == 0
        )

    G = T.applyfunc(project)
    if G.det() not in (-1, 1):
        raise ValueError("projection requires a non-polynomial inverse")
    require_zero(G.subs(u, x) * T - G.subs(u, y), "frame mismatch")
    normalized = cover.gauge(G.inv())
    base = Kisin(cover.p, normalized.matrix.applyfunc(down), base_E)
    base.certify(max_height)
    replay = base.pullback(d).gauge(G)
    if (
        replay.E != cover.E
        or (replay.matrix - A).applyfunc(lambda a: a.expand()).is_zero_matrix
        is not True
    ):
        raise ArithmeticError("failed descent replay")
    return Descent(base, G, d)
