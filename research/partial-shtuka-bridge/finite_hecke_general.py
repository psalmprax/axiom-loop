"""Bounded GL(n,F_p) reference engine; not a Langlands correspondence."""
from itertools import product
from math import isqrt


def prime(p):
    return p >= 2 and all(p % k for k in range(2, isqrt(p) + 1))


def multiply(a, b, p):
    n = len(a)
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(n)) % p
                       for j in range(n)) for i in range(n))


def inverse(a, p):
    n = len(a)
    rows = [list(r) + [int(i == j) for j in range(n)] for i, r in enumerate(a)]
    for j in range(n):
        pivot = next((i for i in range(j, n) if rows[i][j] % p), None)
        if pivot is None:
            return None
        rows[j], rows[pivot] = rows[pivot], rows[j]
        rows[j] = [v * pow(rows[j][j], -1, p) % p for v in rows[j]]
        for i in range(n):
            if i != j:
                c = rows[i][j]
                rows[i] = [(x-c*y) % p for x, y in zip(rows[i], rows[j])]
    return tuple(tuple(r[n:]) for r in rows)


def group(n, p, budget=100000):
    if n < 1 or not prime(p):
        raise ValueError("positive dimension and prime field required")
    if p ** (n*n) > budget:
        raise ValueError("enumeration budget exceeded")
    return tuple(a for flat in product(range(p), repeat=n*n)
                 if inverse(a := tuple(tuple(flat[i*n:(i+1)*n])
                                       for i in range(n)), p) is not None)


def hecke(n, p, budget=100000):
    G = group(n, p, budget)
    B = tuple(g for g in G if all(g[i][j] == 0 for i in range(n) for j in range(i)))
    unseen = set(G)
    cosets = []
    while unseen:
        g = min(unseen)
        D = {multiply(multiply(b, g, p), c, p) for b in B for c in B}
        cosets.append(D)
        unseen -= D
    index = {g: i for i, D in enumerate(cosets) for g in D}
    inverses = {g: inverse(g, p) for g in G}
    # Evaluate at every element, independently checking double-coset invariance.
    table = {}
    for i, D in enumerate(cosets):
        for j in range(len(cosets)):
            values = {}
            for g in G:
                count = sum(index[multiply(inverses[x], g, p)] == j for x in D)
                q, r = divmod(count, len(B))
                if r or (index[g] in values and values[index[g]] != q):
                    raise ArithmeticError("invalid convolution")
                values[index[g]] = q
            table[i, j] = tuple(values[k] for k in range(len(cosets)))
    return G, B, cosets, table
