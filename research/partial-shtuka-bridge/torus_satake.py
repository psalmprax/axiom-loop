"""Finite-support complexes on the discrete affine Grassmannian of a split torus.

Use a homogeneous basis (coweight, cochain degree) and one square differential.
"""

from collections import Counter
from dataclasses import dataclass
from itertools import product

from finite_hecke_general import prime
from sympy import ImmutableMatrix, diag, eye, kronecker_product


@dataclass(frozen=True)
class Complex:
    rank: int
    basis: tuple
    differential: ImmutableMatrix

    def __post_init__(self):
        d = ImmutableMatrix(self.differential)
        object.__setattr__(self, "differential", d)
        n = len(self.basis)
        if (
            self.rank < 1
            or d.shape != (n, n)
            or any(x.is_Rational is not True for x in d)
        ):
            raise ValueError("invalid rational complex")
        for j, (w, k) in enumerate(self.basis):
            if len(w) != self.rank or any(type(x) is not int for x in (*w, k)):
                raise ValueError("integral weights and degrees required")
            for i in range(n):
                if d[i, j] and self.basis[i] != (w, k + 1):
                    raise ValueError("wrong differential degree or stalk")
        if not (d * d).is_zero_matrix:
            raise ValueError("d squared is nonzero")

    def convolve(self, other, budget=512):
        if self.rank != other.rank or len(self.basis) * len(other.basis) > budget:
            raise ValueError("incompatible torus or dimension budget")
        basis = tuple(
            (tuple(a + b for a, b in zip(u, v)), i + j)
            for (u, i), (v, j) in product(self.basis, other.basis)
        )
        signs = diag(*(1 - 2 * (i % 2) for _, i in self.basis))
        d = kronecker_product(
            self.differential, eye(len(other.basis))
        ) + kronecker_product(signs, other.differential)
        return Complex(self.rank, basis, d)

    def cohomology(self):
        """Dual torus weights of cohomology, retaining cochain degrees."""
        out = Counter()
        for label in set(self.basis):
            indices = [i for i, x in enumerate(self.basis) if x == label]
            d = self.differential
            dim = len(indices) - d[:, indices].rank() - d[indices, :].rank()
            if dim:
                out[label] = dim
        return out


def tensor_points(rank, p, weights, budget=100000):
    """Recover tensor automorphisms on weight lines over GF(p).

    The unit and chosen generating lines e_i determine each component by
    multiplicativity and duality. Include generators to separate all points.
    """
    if rank < 1 or not prime(p) or (p - 1) ** rank > budget:
        raise ValueError("invalid rank, field or point budget")
    labels = {(0,) * rank, *weights}
    labels.update(tuple(int(i == j) for j in range(rank)) for i in range(rank))
    if any(len(w) != rank or any(type(k) is not int for k in w) for w in labels):
        raise ValueError("bad weight")

    def evaluate(point, w):
        value = 1
        for t, k in zip(point, w):
            value = value * pow(t, k, p) % p
        return value

    return tuple(
        {w: evaluate(point, w) for w in sorted(labels)}
        for point in product(range(1, p), repeat=rank)
    )


def torus_L_product(left, right, permutation, p):
    """Dual torus points semidirect Z, with permutation Frobenius on coordinates."""
    a, i = left
    b, j = right
    n = len(a)
    if (
        not n
        or len(b) != n
        or sorted(permutation) != list(range(n))
        or not prime(p)
        or any(type(x) is not int or not 0 < x < p for x in (*a, *b))
        or type(i) is not int
        or type(j) is not int
    ):
        raise ValueError("invalid torus data")

    def moved(k):
        cycle = [k]
        while permutation[cycle[-1]] != k:
            cycle.append(permutation[cycle[-1]])
        return cycle[i % len(cycle)]

    return tuple(a[k] * b[moved(k)] % p for k in range(n)), i + j


def classical_roots(kind, n):
    """Pairs (root, coroot) in dual Z^n lattices for SO(2n+1) and Sp(2n)."""
    if kind not in ("B", "C") or n < 2:
        raise ValueError("expected B or C of rank at least two")
    pairs = set()
    for i, s in product(range(n), (-1, 1)):
        e = tuple(s * int(i == k) for k in range(n))
        twice = tuple(2 * x for x in e)
        pairs.add((e, twice) if kind == "B" else (twice, e))
        for j, t in product(range(i), (-1, 1)):
            root = tuple(x + t * int(j == k) for k, x in enumerate(e))
            pairs.add((root, root))
    return frozenset(pairs)
