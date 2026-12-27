"""Finite passive bosonic occupation simulator; integer polynomial coefficients."""
from dataclasses import dataclass
from math import factorial, prod, sqrt
from collections import defaultdict
from fractions import Fraction
import numpy as np


def occupation_factor(q):
    return prod(factorial(x) for x in q)


def validate(matrix, inputs):
    m = len(inputs)
    if not m or len(matrix) != m or any(len(row) != m for row in matrix):
        raise ValueError("square matrix matching modes required")
    if any(type(n) is not int or n < 0 for n in inputs):
        raise ValueError("nonnegative integer occupations required")
    if all(type(x) is int for row in matrix for x in row):
        # Sparse exact Gram matrix: each row contributes outer product.
        gram = defaultdict(int)
        for row in matrix:
            entries = [(j, x) for j,x in enumerate(row) if x]
            for j,x in entries:
                for k,y in entries:
                    gram[j,k] += x*y
        norms = tuple(gram[j,j] for j in range(m))
        if any(n <= 0 for n in norms) or any(v for (j,k),v in gram.items() if j != k):
            raise ValueError("orthogonal transfer columns required")
        return norms
    a = np.asarray(matrix, dtype=complex)
    if not np.isfinite(a).all():
        raise ValueError("finite matrix required")
    gram = a.conj().T @ a
    norms = np.diag(gram).real
    if np.any(norms <= 0) or not np.allclose(gram / np.sqrt(norms[:, None]*norms[None, :]), np.eye(m), rtol=0, atol=1e-12):
        raise ValueError("orthogonal transfer columns required")
    return tuple(float(x) for x in norms)


def polynomial(matrix, inputs):
    """Expand product of input-column linear forms without normalizing."""
    m = len(inputs)
    state = {(0,)*m: 1}
    for j, n in enumerate(inputs):
        transitions = [(i, matrix[i][j]) for i in range(m) if matrix[i][j] != 0]
        for _ in range(n):
            new = defaultdict(int)
            for q, coefficient in state.items():
                for i, v in transitions:
                    p = q[:i] + (q[i]+1,) + q[i+1:]
                    new[p] += coefficient*v
            state = {q: v for q, v in new.items() if v != 0}
    return state


def components(matrix):
    """Bipartite connectivity, never threshold away a small coupling."""
    m = len(matrix)
    left = [set(j for j in range(m) if matrix[i][j] != 0) for i in range(m)]
    right = [set(i for i in range(m) if matrix[i][j] != 0) for j in range(m)]
    seen = set()
    blocks = []
    for j in range(m):
        if j in seen:
            continue
        cols, rows, todo = set(), set(), [j]
        while todo:
            c = todo.pop()
            if c in cols:
                continue
            cols.add(c)
            for r in right[c]:
                rows.add(r)
                todo.extend(left[r] - cols)
        seen |= cols
        blocks.append((tuple(sorted(rows)), tuple(sorted(cols))))
    return blocks


@dataclass
class Factorized:
    matrix: tuple
    inputs: tuple

    def __post_init__(self):
        self.norms = validate(self.matrix, self.inputs)
        self.blocks = []
        self.cache = {}
        for rows, cols in components(self.matrix):
            block = tuple(tuple(self.matrix[i][j] for j in cols) for i in rows)
            inp = tuple(self.inputs[j] for j in cols)
            key = block, inp
            if key not in self.cache:
                self.cache[key] = polynomial(block, inp)
            self.blocks.append((rows, self.cache[key], sum(inp)))

    @property
    def support_size(self):
        return prod(len(p) for _, p, _ in self.blocks)

    @property
    def stored_coefficients(self):
        return sum(len(p) for p in self.cache.values())

    def coefficient(self, q):
        if len(q) != len(self.inputs) or any(type(n) is not int or n < 0 for n in q):
            raise ValueError("invalid output occupation")
        result = 1
        for rows, p, _ in self.blocks:
            result *= p.get(tuple(q[i] for i in rows), 0)
            if result == 0:
                return 0
        return result

    def amplitude(self, q):
        c = self.coefficient(q)
        if c == 0:
            return 0
        denominator = occupation_factor(self.inputs)*prod(v**n for v, n in zip(self.norms, self.inputs))
        return c*sqrt(occupation_factor(q)/denominator)

    def probability(self, q):
        return abs(self.amplitude(q))**2

    def exact_mass(self):
        """Return full probability mass without global support enumeration."""
        if any(type(x) is not int for row in self.matrix for x in row):
            raise ValueError("exact mass needs real integer matrix")
        result = Fraction(1)
        for (block, inp), coefficients in self.cache.items():
            n = len(inp)
            norms = tuple(sum(row[j]**2 for row in block) for j in range(n))
            denominator = occupation_factor(inp)*prod(v**k for v,k in zip(norms,inp))
            mass = Fraction(sum(c*c*occupation_factor(q) for q,c in coefficients.items()), denominator)
            multiplicity = sum(p is coefficients for _,p,_ in self.blocks)
            result *= mass**multiplicity
        return result

    def exact_probability(self, q):
        """For real integer matrices, probability is an exact rational."""
        if any(type(x) is not int for row in self.matrix for x in row):
            raise ValueError("exact probability needs real integer matrix")
        c = self.coefficient(q)
        return Fraction(c*c*occupation_factor(q), occupation_factor(self.inputs)*prod(v**n for v,n in zip(self.norms,self.inputs)))


def direct_probability(matrix, inputs, outputs):
    """Independent labelled-photon permanent by permutation (small only)."""
    from itertools import permutations
    norms = validate(matrix, inputs)
    if sum(inputs) != sum(outputs):
        return 0.0
    cols = [j for j,n in enumerate(inputs) for _ in range(n)]
    rows = [i for i,n in enumerate(outputs) for _ in range(n)]
    if len(cols)>8:
        raise ValueError("reference limited to eight photons")
    # each input-labelled column is assigned a distinct output-labelled slot;
    # empty permutation contributes vacuum amplitude 1.
    s = sum(prod(matrix[rows[k]][cols[j]] for k,j in enumerate(p)) for p in permutations(range(len(cols))))
    return abs(s)**2/(occupation_factor(inputs)*occupation_factor(outputs)*prod(v**n for v,n in zip(norms,inputs)))


def compositions(n, m):
    if m == 1:
        yield (n,)
    else:
        for i in range(n+1):
            for tail in compositions(n-i,m-1):
                yield (i,)+tail


def hadamard_pairs(n):
    return tuple(tuple((1 if i%2==0 or j%2==0 else -1) if i//2==j//2 else 0 for j in range(2*n)) for i in range(2*n))
