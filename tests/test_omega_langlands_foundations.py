from pathlib import Path
import sys
from itertools import product

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "partial-shtuka-bridge"))
from finite_hecke_general import hecke, group, inverse, multiply


def test_prime_field_group_orders():
    for n, p, order in [(1, 5, 4), (2, 2, 6), (2, 3, 48), (3, 2, 168)]:
        G = group(n, p)
        assert len(G) == order
        identity = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
        for g in G:
            assert multiply(g, inverse(g, p), p) == identity


def test_exact_hecke():
    for p in (2, 3, 5):
        G, B, D, t = hecke(2, p)
        assert len(D) == 2
        e = next(i for i, d in enumerate(D) if d == set(B))
        s = 1-e
        assert t[s,s][e] == p
        assert t[s,s][s] == p-1
        for i,j,k,l in product(range(2), repeat=4):
            assert sum(t[i,j][a]*t[a,k][l] for a in range(2)) == sum(t[j,k][a]*t[i,a][l] for a in range(2))
        for i in range(2):
            assert t[e,i] == t[i,e] == tuple(int(i==j) for j in range(2))
