"""Topological charge, field-energy consistency checks and correspondences (W14, W18, W19, W20)."""
import numpy as np
import pytest
import sympy as sp

from axiom_loop.representation import correspondence, fields, topology, validity


@pytest.mark.parametrize("winding,polarity", [(1, -1), (1, 1), (2, -1), (-1, -1)])
def test_skyrmion_number_is_a_whole_number(winding, polarity):
    for helicity in (0.0, np.pi / 2):                    # Neel and Bloch textures
        charge = topology.charge(topology.skyrmion(winding=winding, helicity=helicity, polarity=polarity))
        assert abs(charge - polarity * winding) < 1e-9


def test_charge_survives_smooth_deformations_and_vanishes_for_trivial_textures():
    texture = topology.skyrmion()
    for deformed in (topology.rotate(texture, 0.7), topology.ripple(texture, 0.2), topology.skyrmion(radius=15.0),
                     topology.ripple(topology.rotate(texture, 2.1), 0.1, seed=4)):
        assert abs(topology.charge(deformed) + 1) < 1e-9
    uniform = np.zeros((32, 32, 3))
    uniform[..., 2] = 1.0
    assert abs(topology.charge(uniform)) < 1e-12 and abs(topology.charge(topology.ripple(uniform, 0.3))) < 1e-9
    loop = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    assert topology.winding_number(2 * loop) == pytest.approx(2) and topology.winding_number(0 * loop) == 0


def test_field_energy_table_and_its_weight():
    rows = fields.field_table()
    assert [round(r["joules"] / 1e3) for r in rows[:1]] == [398]
    assert np.allclose([r["joules"] for r in rows], [3.9789e5, 3.9789e7, 3.9789e9, 3.9789e11], rtol=1e-4)
    assert np.allclose([r["kilograms"] for r in rows], [4.43e-12, 4.43e-10, 4.43e-8, 4.43e-6], rtol=2e-3)
    # A thousand tesla in a cubic metre makes the device heavier by 43 micronewtons. It does not lift it.
    assert 4.2e-5 < fields.added_weight(rows[-1]["joules"]) < 4.4e-5
    assert fields.pull_of_energy(rows[-1]["joules"], 1.0) < 1e-15 * fields.STANDARD_GRAVITY


def test_energy_conditions_separate_ordinary_fields_from_exotic_sources():
    density, pressures = fields.magnetic_stress(10.0)
    assert fields.energy_conditions(density, pressures) == dict(null=True, weak=True, dominant=True, strong=True)
    negative_mass = fields.energy_conditions(-1.0, (0.0, 0.0, 0.0))
    assert not negative_mass["weak"] and not negative_mass["dominant"]
    plates = fields.casimir(1e-6)
    assert plates["pressure"] == pytest.approx(-1.3e-3, rel=0.01)           # the measured scale at one micrometre
    assert not fields.energy_conditions(plates["energy_density"], (0.0, 0.0, 0.0))["weak"]
    # The one established negative energy density is tiny: per square metre of plates it weighs -5e-27 kg.
    assert -1e-26 < fields.mass_equivalent(plates["energy_per_area"]) < 0


def test_a_proposed_mechanism_is_screened_against_known_constraints():
    # A sealed box with a kilowatt circulating inside, claimed to push with one newton.
    sealed = fields.screen(thrust=1.0)
    assert not sealed["consistent"] and sealed["findings"][0]["constraint"] == "momentum conservation"
    assert sealed["findings"][0]["shortfall_newtons"] == 1.0
    leaking = fields.screen(thrust=1.0, radiated_power=1000.0)          # the same box radiating the kilowatt away
    assert abs(leaking["findings"][0]["shortfall_newtons"] - (1.0 - 3.3356e-6)) < 1e-9
    assert fields.screen(thrust=1000.0 / fields.C, radiated_power=1000.0)["consistent"]      # a photon rocket is allowed
    assert fields.screen(thrust=9.81, external_force=9.81)["consistent"]                     # so is standing on a table
    assert fields.screen(thrust=5.0, ejected_momentum_rate=5.0)["consistent"]                # and a rocket
    density, pressures = fields.magnetic_stress(10.0)
    assert fields.screen(energy_density=density, pressures=pressures)["consistent"]          # an ordinary magnetic field
    exotic = fields.screen(energy_density=-1.0)
    assert exotic["findings"][0]["constraint"] == "energy conditions" and "weak" in exotic["findings"][0]["violated"]
    megajoule = 1.0e6
    lighter = fields.screen(stored_energy=megajoule, weight_change=-1.0)                     # claims to lose a newton
    assert lighter["findings"][0]["constraint"] == "weight of stored energy"
    assert 1.0e-10 < lighter["findings"][0]["expected_newtons"] < 1.2e-10
    assert fields.screen(stored_energy=megajoule, weight_change=fields.added_weight(megajoule))["consistent"]


def test_vacuum_energy_is_given_once_not_per_cycle():
    closing = fields.casimir_work(1.0, 1e-6, 1e-7)                     # a square metre of plates, 1 micrometre to 100 nm
    assert 4.2e-7 < closing < 4.4e-7                                   # joules, once
    assert fields.casimir_work(1.0, 1e-6, 1e-7) + fields.casimir_work(1.0, 1e-7, 1e-6) == 0
    assert fields.casimir_work(1.0, 1e-6, 1e-6) == 0


def test_regularized_vacuum_sum():
    assert abs(fields.regularized_mode_sum(1e-2) + 1 / 12) < 1e-5
    assert abs(fields.regularized_mode_sum(1e-3) + 1 / 12) < 1e-6


def test_mechanical_and_electrical_oscillators_correspond_exactly():
    mechanical = correspondence.oscillator(2, 3, 5)                           # m, c, k
    electrical = correspondence.oscillator(4, 6, 10)                          # L, R, 1/C
    t, scale, verdict = correspondence.conjugacy(mechanical, electrical)
    assert verdict.status == "proved" and scale == 1 and t.det() != 0
    faster = correspondence.oscillator(1, 3, 10)                              # same damping ratio, twice the rate
    assert not correspondence.conjugacy(mechanical, faster)[2].ok
    t, scale, verdict = correspondence.conjugacy(mechanical, faster, rescale=True)
    assert verdict.status == "proved" and scale == sp.Rational(1, 2)
    assert not correspondence.conjugacy(mechanical, correspondence.oscillator(1, 1, 20), rescale=True)[2].ok
    shear, identity = sp.Matrix([[1, 1], [0, 1]]), sp.eye(2)
    assert "no invertible" in correspondence.conjugacy(shear, identity)[2].scope


def test_velocity_and_momentum_descriptions_correspond():
    m, k = 3, 12
    newton = sp.Matrix([[0, 1], [-sp.Rational(k, m), 0]])                     # (x, v)
    hamilton = sp.Matrix([[0, sp.Rational(1, m)], [-k, 0]])                   # (x, p)
    t, _, verdict = correspondence.conjugacy(newton, hamilton)
    assert verdict.status == "proved"
    assert sp.simplify(t * newton - hamilton * t) == sp.zeros(2, 2)


def test_lagrangian_and_hamiltonian_give_the_same_motion():
    q, v = sp.symbols("q v", real=True)
    m, k, g, length = sp.symbols("m k g l", positive=True)
    h, p, verdict = correspondence.legendre(m * v ** 2 / 2 - k * q ** 2 / 2, q, v)
    assert verdict.status == "proved" and sp.simplify(h - (p ** 2 / (2 * m) + k * q ** 2 / 2)) == 0
    h, p, verdict = correspondence.legendre(m * length ** 2 * v ** 2 / 2 + m * g * length * sp.cos(q), q, v)
    assert verdict.status == "proved"
    assert sp.simplify(h - (p ** 2 / (2 * m * length ** 2) - m * g * length * sp.cos(q))) == 0
    assert not correspondence.legendre(v ** 4 - q ** 2, q, v)[2].ok           # the velocity is not unique


def test_two_laws_are_sorted_into_the_five_relations():
    x, beta = sp.symbols("x beta", positive=True)
    same = correspondence.relation((x + 1) ** 2, x ** 2 + 2 * x + 1, x)
    assert (same["number"], same["relation"], same["verdict"].status) == (1, "identical", "proved")
    # Decay written with a rate constant and with a half-life: one law in two clocks.
    clocks = correspondence.relation(sp.exp(-3 * x), 2 ** (-x), x, maps={"3*x/log(2)": 3 * x / sp.log(2)})
    assert clocks["number"] == 2 and clocks["map"] == "3*x/log(2)" and clocks["verdict"].status == "proved"
    assert correspondence.relation(sp.exp(-3 * x), 2 ** (-x), x)["number"] is None        # no map, no data: just different
    general, classical, _ = validity.kinetic_energy()
    slow = correspondence.relation(general, classical, beta, small=beta, interval=(0.01, 0.9), tolerance=0.01)
    assert slow["number"] == 3 and slow["verdict"].status == "proved" and abs(slow["parts_at"] - 0.1151) < 1e-3
    near = correspondence.relation(general, classical, beta, small=beta, inputs=np.linspace(0.01, 0.05, 9), noise=1e-5)
    far = correspondence.relation(general, classical, beta, small=beta, inputs=np.linspace(0.01, 0.5, 9), noise=1e-5)
    assert near["number"] == far["number"] == 3
    assert not near["told_apart_by_these_measurements"] and far["told_apart_by_these_measurements"]
    assert far["most_telling_input"] == 0.5
    # Without a limit to appeal to, the measurements decide between "cannot tell" and "competing".
    straight, curved = 1 + x, sp.exp(x)
    close = correspondence.relation(straight, curved, x, inputs=np.linspace(0, 0.01, 20), noise=1e-3)
    assert close["number"] == 4 and close["separation"] < 1 and close["verdict"].status == "measured"
    wide = correspondence.relation(straight, curved, x, inputs=np.linspace(0, 1, 20), noise=1e-3)
    assert wide["number"] == 5 and wide["relation"] == "competing" and wide["most_telling_input"] == 1.0
    assert wide["separation"] > 100
