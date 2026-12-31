"""Cross-checks for the integrated finite and rank-one Langlands models."""

import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

import pytest
from sympy import Matrix, diag, eye, zeros

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "research" / "partial-shtuka-bridge")
)
from arithmetic_models import check_representation, gl, identity, matinv, matmul
from composition_series import composition_series
from extension_fields import Field, hecke_generator
from finite_hecke_general import hecke
from hecke_spectrum import discover_relation, project, relation_residual, spectrum
from linear_discovery import hom_basis, invariant_lines
from local_descent import Jets, check_tower, unit_orbits
from quadratic_correspondence import Local, Quadratic, discover_conductors
from representation_models import exhaustive_intertwiners, intertwiners
from torus_satake import Complex, classical_roots, tensor_points, torus_L_product


def test_shape_and_invertibility():
    F = Field(2, (0, 1))
    with pytest.raises(ValueError):
        matmul(F, identity(F, 2), identity(F, 1))
    with pytest.raises(ValueError):
        matinv(F, ((F.one, F.one),))
    assert not check_representation(
        F, iter([0]), lambda a, b: 0, lambda x: ((F.zero,),)
    )


def test_hom_rectangular_and_budget():
    F = Field(2, (1, 1, 1))
    I = identity(F, 2)
    a = (0, 1)
    left = [I, ((a, F.one), (F.zero, F.one))]
    right = [identity(F, 1), ((a,),)]
    assert set(intertwiners(F, left, right)) == set(
        exhaustive_intertwiners(F, left, right)
    )
    assert len(hom_basis(F, left, right)) == 1
    F = Field(2, (0, 1))
    J = identity(F, 10)
    assert len(hom_basis(F, [J], [J])) == 100
    with pytest.raises(ValueError, match="output"):
        list(intertwiners(F, [J], [J], budget=1))


def test_no_lines_but_two_planes():
    F = Field(2, (0, 1))
    z, o = F.zero, F.one
    g = ((z, o, z, z), (o, o, z, z), (z, z, z, o), (z, z, o, o))
    assert not list(invariant_lines(F, [g]))
    result = composition_series(F, [g])
    assert result.split and [len(a[0]) for a in result.factors] == [2, 2]
    with pytest.raises(ValueError, match="budget"):
        composition_series(F, [g], budget=1)
    assert len(composition_series(F, gl(F, 2)).factors) == 1


@pytest.mark.parametrize("p,diagonal,split", [(2, 1, False), (3, 2, True)])
def test_extension_splitting(p, diagonal, split):
    F = Field(p, (0, 1))
    g = ((F.one, F.one), (F.zero, (diagonal,)))
    result = composition_series(F, [g])
    assert result.split is split and len(result.factors) == 2
    if split:
        assert result.basis != identity(F, 2)


@pytest.mark.parametrize("q", [2, 3, 5])
def test_spectral_discovery_against_double_cosets(q):
    _, B, cosets, t = hecke(2, q)
    e = cosets.index(set(B))
    s = 1 - e
    observed = Matrix([t[e, s], t[s, s]]).T.extract([e, s], [0, 1])
    coefficients = discover_relation([observed])
    assert coefficients == (-q, 1 - q)
    H, parts = spectrum((1, 0), q)
    assert relation_residual(H, coefficients) == zeros(6)
    assert relation_residual(H + eye(6), coefficients) != zeros(6)
    assert set(parts) == {q, -1} and parts[q] * parts[-1] == zeros(6)
    with pytest.raises(ValueError):
        discover_relation([observed], max_degree=1)


def test_weighted_spectrum_and_sparse_high_rank():
    H, parts = spectrum((1, 1), 2)
    assert len(parts) == 4 and (
        sum((a * P for a, P in parts.items()), zeros(6)) - H
    ).applyfunc(lambda x: x.expand()) == zeros(6)
    assert sum(P.rank() for P in parts.values()) == 6
    with pytest.raises(ValueError, match="budget"):
        spectrum((1,) * 5, 3)
    w = tuple(range(100))
    s = w[:1] + (2, 1) + w[3:]
    v = {w: 7, s: -2}
    plus, minus = project(v, 1, 4)
    for a, piece in [(4, plus), (-1, minus)]:
        assert hecke_generator(piece, 1, 4) == {u: a * x for u, x in piece.items()}
    assert {u: plus.get(u, 0) + minus.get(u, 0) for u in v} == v


@pytest.mark.parametrize("r", [3, 5, 7, 11, 13, 17, 19, 23, 29, 31])
def test_quadratic_reciprocity(r):
    Q = Quadratic(r)
    places = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43)
    assert not Q.discrepancies({p: Q.automorphic_factor(p) for p in places})
    assert Q.artin(r).polynomial() == (1,)
    assert Q.artin(r).tensor(Q.artin(r)).polynomial() == (1, -1)
    assert Q.coefficients_from_factors(128) == tuple(
        Q.coefficient(i) for i in range(1, 129)
    )
    for x in (-1, r, Fraction(-15, 14), Fraction(2, r**2)):
        assert Q.principal(x) == 1


def test_discovery_and_falsification():
    Q = Quadratic(23)
    samples = {p: Q.artin(p).polynomial() for p in (2, 3, 5, 7, 11, 13, 17, 19)}
    assert discover_conductors(samples, 50) == (23,)
    assert len(discover_conductors({2: samples[2]}, 50)) > 1
    assert not Q.discrepancies({p: Q.automorphic_factor(p) for p in (29, 31, 37)})
    assert set(Q.discrepancies({29: (1, 0), 31: Q.automorphic_factor(31)})) == {29}
    with pytest.raises(ValueError):
        Q.idele({23: (1, 23)})


def test_monodromy_invariants():
    N = Matrix([[0, 1], [0, 0]])
    assert Local(3, diag(2, 6), eye(2), N).polynomial() == (1, -2)
    with pytest.raises(ValueError):
        Local(3, diag(6, 2), eye(2), N).polynomial()
    with pytest.raises(ValueError):
        Local(3, eye(2), N, zeros(2)).polynomial()


def test_root_pairings_and_L_action():
    pairs = classical_roots("B", 3)
    assert len(pairs) == 18 and classical_roots("C", 3) == {(b, a) for a, b in pairs}
    assert all(sum(x * y for x, y in zip(a, b)) == 2 for a, b in pairs)

    def mul(a, b):
        return torus_L_product(a, b, (1, 2, 0), 7)

    a, b, c = ((1, 2, 3), -1), ((4, 5, 6), 2), ((3, 4, 5), 0)
    assert mul(a, b) != mul(b, a)
    assert mul(a, mul(b, c)) == mul(mul(a, b), c)


def test_torus_convolution_cohomology_and_fiber_functor():
    # Contractible pair and a surviving degree-one line in a different stalk.
    X = Complex(
        2,
        (((0, 0), 0), ((0, 0), 1), ((1, -1), 1)),
        Matrix([[0, 0, 0], [1, 0, 0], [0, 0, 0]]),
    )
    assert X.cohomology() == {((1, -1), 1): 1}
    Y = X.convolve(X)
    assert Y.cohomology() == {((2, -2), 2): 1}
    points = tensor_points(2, 5, [(1, -1), (2, -2)])
    assert len(points) == 16
    for t in points:
        assert t[1, -1] * t[0, 1] % 5 == t[1, 0]
        assert t[2, -2] == t[1, -1] ** 2 % 5
    with pytest.raises(ValueError, match="squared"):
        Complex(
            1,
            (((0,), 0), ((0,), 1), ((0,), 2)),
            Matrix([[0, 0, 0], [1, 0, 0], [0, 1, 0]]),
        )


@pytest.mark.parametrize("p,f", [(2, (1, 1, 1)), (3, (1, 0, 1))])
def test_witt_against_universal_length_two_polynomials(p, f):
    from math import comb

    F = Field(p, f)
    R = Jets(F, 2)
    elements = list(product(range(p), repeat=F.n))
    for a, b in product(elements, repeat=2):
        x, y = (a, b), (b, a)
        carry = F.zero
        for i in range(1, p):
            c = (-comb(p, i) // p,) + (0,) * (F.n - 1)
            carry = F.add(carry, F.mul(c, F.mul(F.power(a, i), F.power(b, p - i))))
        assert R.add(x, y) == (F.add(a, b), F.add(F.add(a, b), carry))
        assert R.mul(x, y) == (F.mul(a, b), F.add(F.power(a, p + 1), F.power(b, p + 1)))
        assert R.sigma(R.mul(x, y)) == R.mul(R.sigma(x), R.sigma(y))


@pytest.mark.parametrize("mixed", [False, True])
def test_moduli_and_gauges(mixed):
    F = Field(2, (1, 1, 1))
    R = Jets(F, 3, mixed)
    classes = unit_orbits(R)
    assert len(classes) == len({o.norm for o in classes}) == 4
    assert all(o.stabilizer == 4 and len(o.gauges) == 12 for o in classes)
    assert sum(len(o.gauges) for o in classes) == 48
    assert R.add(R.one, R.one) == ((F.zero, F.one, F.zero) if mixed else R.zero)
    u = ((0, 1), F.one, (1, 1))
    b = (F.one, (0, 1), F.zero)
    levels = [(2, u[:k], b[:k]) for k in range(1, 4)]
    assert check_tower(F, levels, mixed)[-1][2] == R.norm(u)
    with pytest.raises(ValueError, match="incompatible"):
        check_tower(F, levels[:2] + [(3, u, b)], mixed)
    with pytest.raises(ValueError, match="budget"):
        unit_orbits(R, budget=47)


def test_integrated_audit():
    from langlands_audit import audit

    results = audit()
    assert results["monic_quadratic_low_coefficients"] == ["-q", "1 - q"]
    assert results["conductor_candidates"] == [23]
    assert results["residual_checks"] == 21
    assert results["rejected_mutations"] == 3
