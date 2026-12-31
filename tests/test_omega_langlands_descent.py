"""Cross-checks for effective descent and level-one cohomological realizations."""

import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

import pytest
from sympy import Matrix, eye, kronecker_product, simplify, zeros

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "research" / "partial-shtuka-bridge")
)
from character_transfer import character, restrict, satake_polynomial
from descent_audit import audit
from kisin_modules import Kisin, u
from modular_realization import (
    geometric_factor,
    geometric_trace,
    hecke_matrix,
    hecke_projectors,
    realization,
)
from prism_descent import descend, transition, x, y
from satake_diagrams import Diagram, basis, compare_hom, symmetric_projector


def test_audit():
    r = audit()
    assert (
        r["covers"] == 8
        and r["local_polynomials"] == 75
        and r["frobenius_traces"] == 168
    )
    assert r["diagram_compositions"] == 71 and r["endomorphism_ranks"] == [
        1,
        1,
        2,
        5,
        14,
    ]


@pytest.mark.parametrize("p,d", [(2, 2), (3, 3), (5, 2)])
def test_effective_recovery_and_gauge(p, d):
    E = u**2 + p * u + p
    M = Kisin(p, [[0, E], [1, 0]], E)
    g = Matrix([[1, u + u**d], [0, 1]])
    A = M.pullback(d).gauge(g)
    certificate = descend(A, d, transition(g), 1)
    # A base change of frame invisible on the overlap need not be recovered.
    assert certificate.base == M.gauge([[1, u], [0, 1]])
    assert certificate.frame == Matrix([[1, u], [0, 1]])
    assert M.pullback(d).pullback(2) == M.pullback(2 * d)
    assert M.pullback(d).tensor(M.pullback(d)) == M.tensor(M).pullback(d)
    assert M.certify(1).slopes == A.certify(1).slopes
    with pytest.raises(ValueError, match="incompatible"):
        M.tensor(M.pullback(d))


def test_false_descent():
    M = Kisin(3, [[0, u - 3], [1, 0]]).pullback(2)
    with pytest.raises(ValueError, match="diagonal"):
        descend(M, 2, -eye(2), 1)
    with pytest.raises(ValueError, match="cocycle"):
        descend(M, 2, [[1, (x - y) ** 2], [0, 1]], 1)
    with pytest.raises(ValueError, match="Frobenius"):
        descend(M, 2, transition([[1, u], [0, 1]]), 1)
    with pytest.raises(ValueError, match="power cover"):
        descend(M, 3, eye(2), 1)
    for E in (u**2 + 1, u**2 + u + 3, u**2 + 9, 3 * u + 3):
        with pytest.raises(ValueError, match="Eisenstein"):
            Kisin(3, eye(2), E)
    # Equivalent transition representatives must have the same descent.
    assert descend(M, 2, [[1, x * x - y * y], [0, 1]], 1).base == Kisin(
        3, [[0, u - 3], [1, 0]]
    )


@pytest.mark.parametrize("p,tau", [(5, 4830), (7, -16744), (11, 534612), (13, -577738)])
def test_delta(p, tau):
    assert geometric_trace(12, p) == tau
    assert geometric_factor(12, p) == (1, -tau, p**11)
    assert hecke_matrix(12, p) == Matrix([[tau]])
    assert geometric_trace(12, p, 2) == tau * tau - 2 * p**11


def test_higher_cohomology_and_bounds():
    assert geometric_trace(4, 5) == 0 and geometric_factor(4, 5) == (1,)
    assert geometric_factor(36, 5) == tuple(realization(36, 5).charpoly().all_coeffs())
    with pytest.raises(ValueError, match="budget"):
        geometric_factor(36, 7)
    with pytest.raises(ValueError):
        geometric_trace(12, 3)
    with pytest.raises(ValueError):
        geometric_trace(13, 5)
    with pytest.raises(ValueError):
        hecke_projectors(36, 5)


def test_coherent_eigenprojectors():
    P, Q = hecke_projectors(24, 5).values()
    assert P.rank() == Q.rank() == 2
    assert (P * Q).applyfunc(simplify) == zeros(4)
    for p in (5, 7, 11, 13):
        F = realization(24, p)
        assert (P * F - F * P).applyfunc(simplify) == zeros(4)
        assert (Q * F - F * Q).applyfunc(simplify) == zeros(4)
        assert simplify((P * F).trace() + (Q * F).trace()) == geometric_trace(24, p)


def test_exceptional_and_principal_restrictions():
    G2 = ((2, -1), (-3, 2))
    A2 = ((2, -1), (-1, 2))
    F4 = ((2, -1, 0, 0), (-1, 2, -1, 0), (0, -2, 2, -1), (0, 0, -1, 2))
    assert sum(character(F4, (1, 0, 0, 0)).values()) == 26
    assert sum(character(F4, (0, 0, 0, 1)).values()) == 52
    mapping = ((0, 1), (1, 1))
    parts = restrict(G2, (1, 0), A2, mapping)
    assert parts == {(0, 0): 1, (1, 0): 1, (0, 1): 1}
    assert restrict(A2, (1, 0), ((2,),), ((2, 2),)) == {(2,): 1}
    # Independent torus evaluation on both sides of the restriction.
    for a, b in ((2, 3), (-1, 5), (Fraction(1, 2), 7)):
        expected = (1,)
        for label in parts:
            poly = satake_polynomial(character(A2, label), (a, b))
            coeff = [0] * (len(poly) + len(expected) - 1)
            for i, j in product(range(len(expected)), range(len(poly))):
                coeff[i + j] += expected[i] * poly[j]
            expected = tuple(coeff)
        assert satake_polynomial(character(G2, (1, 0)), (b, a * b)) == expected
    with pytest.raises(ValueError, match="budget"):
        character(G2, (100, 100), budget=20)
    with pytest.raises(ValueError, match="invariant"):
        restrict(G2, (1, 0), A2, ((1, 0), (0, 0)))


def test_rigidity_and_interchange():
    cup, cap, wire = basis(0, 2)[0], basis(2, 0)[0], basis(1, 1)[0]
    assert cup.then(cap) == (-2, basis(0, 0)[0])
    assert cup.tensor(wire).then(wire.tensor(cap)) == (1, wire)
    assert wire.tensor(cup).then(cap.tensor(wire)) == (1, wire)
    for f, g in product(basis(2, 2), repeat=2):
        assert f.tensor(g).matrix() == kronecker_product(f.matrix(), g.matrix())
        for h in basis(2, 2):
            a, c = f.then(g)
            b, d = c.then(h)
            e, l = g.then(h)
            k, m = f.then(l)
            assert (a * b, d) == (e * k, m)
    assert compare_hom(1, 2) == 0
    with pytest.raises(ValueError, match="crossing"):
        Diagram(2, 2, ((0, 3), (1, 2)))


@pytest.mark.parametrize("n", range(2, 6))
def test_karoubi_summand(n):
    P = symmetric_projector(n)
    assert P * P == P and P.rank() == n + 1
    cap = basis(2, 0)[0].matrix()
    for i in range(n - 1):
        assert (
            kronecker_product(eye(2**i), cap, eye(2 ** (n - i - 2))) * P
        ).is_zero_matrix
