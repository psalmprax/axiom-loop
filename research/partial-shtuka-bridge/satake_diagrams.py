"""Diagrammatic SL2 tensor category for the minuscule PGL2 generator.

Number source vertices left to right, then target vertices left to right.
Use the alternating evaluation and its inverse coevaluation, loop value -2.
"""

from dataclasses import dataclass
from itertools import product

from satake_fibres import flag_polynomial
from sympy import ImmutableMatrix, Rational, eye, kronecker_product


def _matchings(boundary):
    if not boundary:
        yield ()
    for i in range(1, len(boundary), 2):
        for inside in _matchings(boundary[1:i]):
            for outside in _matchings(boundary[i + 1 :]):
                yield ((boundary[0], boundary[i]),) + inside + outside


def basis(m, n):
    if any(type(x) is not int or x < 0 for x in (m, n)) or m + n > 12:
        raise ValueError("diagram budget")
    boundary = tuple(range(m)) + tuple(reversed(range(m, m + n)))
    return tuple(Diagram(m, n, pairs) for pairs in _matchings(boundary))


@dataclass(frozen=True)
class Diagram:
    source: int
    target: int
    pairs: tuple

    def __post_init__(self):
        m, n = self.source, self.target
        if any(type(x) is not int or x < 0 for x in (m, n)) or m + n > 12:
            raise ValueError("diagram budget")
        pairs = tuple(sorted(tuple(sorted(pair)) for pair in self.pairs))
        if any(len(pair) != 2 for pair in pairs) or sorted(
            v for pair in pairs for v in pair
        ) != list(range(m + n)):
            raise ValueError("not a pairing")

        def position(i):
            return i if i < m else 2 * m + n - 1 - i

        arcs = sorted(sorted((position(a), position(b))) for a, b in pairs)
        if any(a < c < b < d for (a, b), (c, d) in product(arcs, repeat=2)):
            raise ValueError("crossing arcs")
        object.__setattr__(self, "pairs", pairs)

    def tensor(self, other):
        m = self.source + other.source

        def shift(D, left, right):
            def move(i):
                return i + left if i < D.source else m + right + i - D.source

            return tuple((move(a), move(b)) for a, b in D.pairs)

        return Diagram(
            m,
            self.target + other.target,
            shift(self, 0, 0) + shift(other, self.source, self.target),
        )

    def then(self, other):
        """Glue, count internal circles and return scalar and residual diagram."""
        if self.target != other.source:
            raise ValueError("incompatible boundaries")
        m, k, n = self.source, self.target, other.target
        parent = list(range(m + k + n))

        def root(i):
            while parent[i] != i:
                i = parent[i]
            return i

        for D, offset in ((self, 0), (other, m)):
            for a, b in D.pairs:
                parent[root(a + offset)] = root(b + offset)
        components = {}
        for i in range(m + n):
            components.setdefault(root(i if i < m else i + k), []).append(i)
        loops = len({root(i) for i in range(m + k + n)}) - len(components)
        return (-2) ** loops, Diagram(m, n, tuple(components.values()))

    def matrix(self):
        """Realize the diagram independently on the tensor power of Q^2."""
        m, n = self.source, self.target

        def entry(i, j):
            bits = tuple((int(j) >> r) & 1 for r in reversed(range(m))) + tuple(
                (int(i) >> r) & 1 for r in reversed(range(n))
            )
            value = 1
            for a, b in self.pairs:
                if a < m <= b:
                    value *= int(bits[a] == bits[b])
                elif b < m:
                    value *= bits[b] - bits[a]
                else:
                    value *= bits[a] - bits[b]
            return value

        return ImmutableMatrix(2**n, 2**m, entry)


def compare_hom(m, n):
    """Compare Hom rank to the determinant endpoint in the GL2 lift."""
    if m + n > 8:
        raise ValueError("matrix budget")
    diagrams = basis(m, n)
    if not diagrams:
        return 0
    size = (m + n) // 2
    expected = flag_polynomial((size, size), (1,) * (m + n))[-1] if size else 1
    rank = ImmutableMatrix([list(d.matrix()) for d in diagrams]).rank()
    if rank != len(diagrams) or rank != expected:
        raise ArithmeticError("diagram/fibre rank mismatch")
    return rank


def symmetric_projector(n):
    """Jones–Wenzl recursion in the loop -2 convention."""
    if type(n) is not int or not 1 <= n <= 6:
        raise ValueError("projector budget")
    P = eye(2)
    cup = basis(0, 2)[0]
    _, turnback = basis(2, 0)[0].then(cup)
    for k in range(2, n + 1):
        Q = kronecker_product(P, eye(2))
        U = kronecker_product(eye(2 ** (k - 2)), turnback.matrix())
        P = Q + Rational(k - 1, k) * Q * U * Q
        if P * P != P or P.trace() != k + 1 or not (U * P).is_zero_matrix:
            raise ArithmeticError("projector certificate")
    return P
