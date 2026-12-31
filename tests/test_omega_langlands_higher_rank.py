"""Independent and negative tests of the higher-rank bridge."""

import sys
from fractions import Fraction
from itertools import permutations, product
from pathlib import Path

import pytest
from sympy import Matrix, diag, eye, kronecker_product, zeros

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "research" / "partial-shtuka-bridge")
)
from artin_gl2 import (
    CUBICS,
    artin_coefficients,
    artin_local,
    artin_projectors,
    conductor,
    match_forms,
    reduced_forms,
    standard_action,
    tensor_stabilizer,
    theta_coefficients,
)
from functorial_transfer import transfer, unramified_polynomial
from higher_rank_audit import audit
from kisin_modules import Kisin, u
from quadratic_correspondence import Local
from satake_fibres import (
    compare_satake,
    decompose_character,
    exterior_tensor,
    flag_polynomial,
)


def test_audit():
    receipt = audit()
    assert receipt["held_out_coefficients"] == 3968
    assert receipt["transfer_places"] == 72
    assert receipt["convolutions"] == 35
    assert receipt["nonempty_endpoints"] == 141
    assert receipt["tensor_cube_ranks"] == {"unit": 1, "sign": 1, "standard": 6}


def test_level_23_eta_product():
    # A third path, independent of both local point counts and theta enumeration.
    n = 256
    a = [0, 1] + [0] * (n - 1)
    for step in (1, 23):
        for i in range(step, n + 1, step):
            for j in range(n, i - 1, -1):
                a[j] -= a[j - i]
    assert (
        tuple(a[1:]) == theta_coefficients(23, n) == artin_coefficients(CUBICS[23], n)
    )


def test_wrong_level_and_false_prefix_matches():
    matches = match_forms(CUBICS[23], CUBICS, 1, 128)
    assert len(matches) == 8
    assert not matches[23] and all(indices for d, indices in matches.items() if d != 23)
    assert match_forms(CUBICS[23], [31], 16, 128) == {}
    with pytest.raises(ValueError, match="reducible"):
        conductor((0, 0, -1))
    with pytest.raises(ValueError, match="class number"):
        reduced_forms(7)
    with pytest.raises(ValueError):
        artin_local(CUBICS[23], 9)
    with pytest.raises(ValueError):
        match_forms(CUBICS[23], CUBICS, 128, 128)


def test_tensor_stabilizer_and_motivic_projectors():
    group = tensor_stabilizer()
    assert len(group) == 6
    assert {tuple(g) for g in group} == {
        tuple(standard_action(p)) for p in permutations(range(3))
    }
    for a, b in product(group, repeat=2):
        assert a * b in group
    P = artin_projectors(2)
    assert {k: v.rank() for k, v in P.items()} == {"unit": 1, "sign": 1, "standard": 2}
    for g in group:
        action = kronecker_product(g, g)
        assert all(action * v == v * action for v in P.values())
        assert action * P["sign"] == g.det() * P["sign"]
        assert action * P["unit"] == P["unit"]
        assert (action * P["standard"]).trace() == g.trace()


@pytest.mark.parametrize(
    "kind,degree",
    [
        ("symmetric", 0),
        ("symmetric", 1),
        ("symmetric", 3),
        ("exterior", 2),
        ("exterior", 3),
    ],
)
def test_transfer_from_euler_polynomial(kind, degree):
    A = Matrix([[2, 1, 0], [0, 2, 1], [0, 0, -1]])
    L = Local(5, A, eye(3), zeros(3))
    result = transfer(L, degree, kind)
    assert result.polynomial() == unramified_polynomial(L.polynomial(), degree, kind)
    assert transfer(L, degree, kind, twist=-1).phi == result.phi / A.det()


def test_monodromy_inertia_and_functoriality():
    L = Local(3, diag(2, 6), eye(2), Matrix([[0, 1], [0, 0]]))
    assert transfer(L, 3).polynomial() == (1, -8)
    assert transfer(L, 2, "exterior").polynomial() == (1, -12)
    ram = artin_local(CUBICS[23], 23)
    assert ram.polynomial() == (1, -1)
    assert transfer(ram, 2).polynomial() == (1, -2, 1)
    assert transfer(ram, 2, "exterior").polynomial() == (1,)
    assert unramified_polynomial(ram.polynomial(), 2) != transfer(ram, 2).polynomial()

    def sym(A):
        return transfer(Local(7, A, eye(2), zeros(2)), 4).phi

    A, B = Matrix([[1, 2], [0, 1]]), Matrix([[2, 0], [1, 1]])
    assert sym(A * B) == sym(A) * sym(B)
    with pytest.raises(ValueError, match="budget"):
        transfer(ram, 65)
    with pytest.raises(ValueError):
        transfer(ram, 3, "exterior")


def test_g2_and_invalid_characters():
    A = ((2, -1), (-3, 2))
    weights = [(1, 0), (-1, 1), (2, -1), (-2, 1), (1, -1), (-1, 0), (0, 0)]
    assert decompose_character(A, {w: 1 for w in weights}) == {(1, 0): 1}
    with pytest.raises(ValueError, match="invariant"):
        decompose_character(A, {(1, 0): 1})
    with pytest.raises(ValueError, match="finite"):
        decompose_character(((2, -2), (-2, 2)), {(0, 0): 1})
    with pytest.raises(ValueError, match="negative"):
        decompose_character(((2,),), {(2,): 1, (-2,): 1})


@pytest.mark.parametrize("q", [2, 3, 5])
def test_direct_lattice_flags(q):
    # N(x,y,z)=(y,0,0). Count flags 0<L<H<V with N H in L and N V in H.
    points = [
        v for v in product(range(q), repeat=3) if next((x for x in v if x), 0) == 1
    ]
    count = 0
    for line, normal in product(points, repeat=2):
        if line[1] or normal[0] or sum(a * b for a, b in zip(line, normal)) % q:
            continue
        if line == (1, 0, 0) or normal == (0, 1, 0):
            count += 1
    poly = flag_polynomial((2, 1), (1, 1, 1))
    assert sum(c * q**i for i, c in enumerate(poly)) == count == 2 * q + 1
    assert compare_satake(3, (1, 1, 1)) == {(3,): 1, (2, 1): 2, (1, 1, 1): 1}


def test_minuscule_order_and_bounds():
    assert compare_satake(4, (1, 2, 3)) == compare_satake(4, (3, 1, 2))
    assert compare_satake(3, (3, 2)) == {(2, 2, 1): 1}
    assert flag_polynomial((3,), (1, 2)) == ()
    with pytest.raises(ValueError, match="budget"):
        flag_polynomial((1, 1, 1, 1), (2, 2), budget=5)
    with pytest.raises(ValueError, match="budget"):
        exterior_tensor(10, (1, 1), budget=20)


@pytest.mark.parametrize("p", [2, 3, 5])
def test_kisin_height_slopes_and_tensor(p):
    M = Kisin(p, [[0, u - p], [1, 0]])
    cert = M.certify(1)
    assert cert.elementary == (0, 1) and cert.slopes == (Fraction(1, 2),) * 2
    assert cert.inverse_after_scaling == M.matrix
    B = M.gauge([[1, u + 1], [0, 1]])
    assert B.certify(1).slopes == cert.slopes
    assert B.certify(1).elementary == cert.elementary
    assert B.gauge([[1, -u - 1], [0, 1]]).matrix == M.matrix
    assert M.tensor(M).certify(2).slopes == (1, 1, 1, 1)
    assert M.tensor(M).certify(2).elementary == (0, 1, 1, 2)
    assert Kisin(p, diag(1, (u - p) ** 2)).certify(2).slopes == (0, 2)
    for k in range(1, 6):
        assert B.fibre(k + 1) % p**k == B.fibre(k)


def test_height_rejects_vertical_factors_and_wrong_divisors():
    for value in (0, 3, u, 3 * (u - 3), u - 6):
        with pytest.raises(ValueError):
            Kisin(3, [[value]]).certify(5)
    assert Kisin(3, [[u + 2]]).certify(0).elementary == (0,)
    with pytest.raises(ValueError, match="height"):
        Kisin(3, [[(u - 3) ** 2]]).certify(1)
    with pytest.raises(ValueError, match="unimodular"):
        Kisin(3, [[1]]).gauge([[3]])
    with pytest.raises(ValueError):
        Kisin(4, [[1]])
