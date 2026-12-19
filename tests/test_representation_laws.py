"""Invariants, symmetries, changes of variable and domains of validity (W03, W04, W11, W12, W15)."""
import numpy as np
import pytest
import sympy as sp

from axiom_loop.representation import invariants, symmetry, validity, variables

x, y, u, w = sp.symbols("x y u w", real=True)


def test_known_invariants_of_textbook_systems_are_recovered_and_proved():
    result = invariants.benchmark()
    assert result["known"] == 23 and result["rate"] >= 0.9
    for row in result["systems"]:
        assert row["recovered"] == row["known"], row
        assert row["proved"] == row["found"] >= 1, row


def test_only_true_invariants_are_reported():
    found = invariants.invariants((u, -4 * x), (x, u), 2)
    assert len(found) == 1 and found[0][1].status == "proved"
    assert invariants.spans(u ** 2 / 2 + 2 * x ** 2, found, (x, u))
    assert not invariants.spans(u ** 2 / 2 - 2 * x ** 2, found, (x, u))
    assert invariants.invariants((u, -4 * x - u), (x, u), 2) == []               # friction: nothing is conserved
    plane = invariants.invariants((u, w, -x, -y), (x, y, u, w), 2)
    assert len(plane) == 4 and invariants.independent([e for e, _ in plane], (x, y, u, w)) == 3


def test_rotation_symmetry_and_its_conserved_quantity():
    field, names = (u, w, -x, -y), (x, y, u, w)
    found = symmetry.symmetries(field, names)
    assert found and all(v.status == "proved" for _, _, v in found)
    rotation = sp.Matrix([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 0, -1], [0, 0, 1, 0]])
    span = sp.Matrix([list(g) for g, _, _ in found])
    assert span.rank() == sp.Matrix([*span.tolist(), list(rotation)]).rank()         # rotation is among them
    hamiltonian = (u ** 2 + w ** 2 + x ** 2 + y ** 2) / 2
    quantity, verdict = symmetry.conserved_quantity(rotation, hamiltonian, (x, y), (u, w))
    assert verdict.status == "proved" and sp.expand(quantity - (x * w - y * u)) == 0
    assert not symmetry.conserved_quantity(sp.eye(4), hamiltonian, (x, y), (u, w))[1].ok      # scaling is not canonical
    # Anisotropic oscillator: the rotation is no longer a symmetry.
    lopsided = symmetry.symmetries((u, w, -x, -4 * y), names)
    spread = sp.Matrix([list(g) for g, _, _ in lopsided])
    assert spread.rank() < sp.Matrix([*spread.tolist(), list(rotation)]).rank()


def test_scaling_symmetry_gives_keplers_third_law():
    a, b, c, d = sp.symbols("a b c d", positive=True)
    radius = sp.sqrt(a ** 2 + b ** 2)
    found = symmetry.symmetries((c, d, -a / radius ** 3, -b / radius ** 3), (a, b, c, d),
                                diagonal=True, rescale_time=True)
    assert len(found) == 1
    g, rate, verdict = found[0]
    assert verdict.status == "proved" and list(g.diagonal()) == [1, 1, sp.Rational(-1, 2), sp.Rational(-1, 2)]
    assert rate == sp.Rational(-3, 2)              # lengths scale by s, times by s**(3/2)


def test_changes_of_variable_that_linearize():
    r, k, t, x0 = sp.symbols("r K t x_0", positive=True)
    p = sp.Symbol("p", positive=True)
    logistic = r * p * (1 - p / k)
    hits = {h["name"]: h for h in variables.linearize(logistic, p)}
    assert sp.simplify(hits["x**(-1)"]["a"] + r) == 0 and sp.simplify(hits["x**(-1)"]["b"] - r / k) == 0
    solution, verdict = variables.closed_form(logistic, p, x0, t)
    assert verdict.status == "proved"
    assert sp.simplify(solution - k * x0 * sp.exp(r * t) / (k + x0 * (sp.exp(r * t) - 1))) == 0
    bernoulli = {h["name"] for h in variables.linearize(2 * p + 5 * p ** 3, p)}
    assert bernoulli == {"x**(-2)"}
    blow_up, verdict = variables.closed_form(p ** 2, p, x0, t)
    assert verdict.ok and sp.simplify(blow_up - x0 / (1 - x0 * t)) == 0
    gompertz = {h["name"]: h for h in variables.linearize(r * p * sp.log(k / p), p)}
    assert sp.simplify(gompertz["log(x)"]["a"] + r) == 0
    assert variables.linearize(sp.sin(p), p) == []
    assert not variables.closed_form(sp.sin(p), p, x0, t)[1].ok


def test_classical_kinetic_energy_is_the_slow_limit_and_where_it_fails():
    general, classical, beta = validity.kinetic_energy()
    assert validity.nested(general, classical, beta).status == "proved"
    assert not validity.nested(general, beta, beta).ok
    assert validity.corrections(general, beta, 8) == beta ** 2 / 2 + 3 * beta ** 4 / 8 + 5 * beta ** 6 / 16
    ratio = sp.lambdify(beta, general / classical, "numpy")
    # The document's table has 3.1958 at 0.9c; the value is 3.1955.
    assert np.allclose(ratio(np.array([0.01, 0.1, 0.5, 0.9, 0.99])),
                       [1.000075, 1.007563, 1.237604, 3.195450, 12.424883], rtol=2e-6)
    assert 0.114 < validity.boundary(general, classical, beta, 0.01, 1e-3, 0.9) < 0.116
    with pytest.raises(ValueError):
        validity.boundary(general, classical, beta, 0.01, 0.5, 0.9)


def test_breakdown_and_next_term_are_found_from_measurements():
    general, _, beta = validity.kinetic_energy()
    speeds = np.linspace(0.02, 0.6, 120)
    energy = sp.lambdify(beta, general, "numpy")(speeds)
    found = validity.detect_breakdown(speeds, energy, lambda v: v ** 2)
    assert abs(found["constant"] - 0.5) < 1e-3
    assert found["exponent"] == 2 and abs(found["fitted_exponent"] - 2) < 0.15
    assert abs(found["coefficient"] - 0.375) < 0.01                               # next term 3/8 beta^4
    assert 0.11 < found["breaks_at"] < 0.125
    where, spread = validity.separating_input(lambda v: v ** 2 / 2, sp.lambdify(beta, general, "numpy"),
                                              np.linspace(0.05, 0.95, 19))
    assert where == pytest.approx(0.95) and spread > 0.4
