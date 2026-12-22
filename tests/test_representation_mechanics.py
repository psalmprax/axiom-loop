"""Collective coordinates, signed-phase power transfer and the momentum account (W05, W06)."""
from fractions import Fraction

import numpy as np
import pytest
import sympy as sp

from axiom_loop.representation import conservation, modes, transfer


def system(n, seed):
    rng = np.random.default_rng(seed)
    a, b = rng.standard_normal((n, n)), rng.standard_normal((n, n))
    return a @ a.T + n * np.eye(n), b @ b.T + n * np.eye(n)       # coupled through mass and stiffness


def test_two_equal_masses_decouple_exactly():
    m, k, kc = sp.symbols("m k k_c", positive=True)
    plus, minus = modes.two_masses_exact()
    assert sp.simplify(plus - k / m) == 0 and sp.simplify(minus - (k + 2 * kc) / m) == 0


@pytest.mark.parametrize("n", [2, 3, 6])
def test_mode_coordinates_decouple_and_reproduce_the_coupled_motion(n):
    mass, stiffness = system(n, n)
    omega, shapes = modes.normal_modes(mass, stiffness)
    assert modes.verify(mass, stiffness, shapes).status == "measured"
    assert not modes.verify(mass, stiffness, shapes @ system(n, 99)[0]).ok       # a wrong change of variables
    rng = np.random.default_rng(n)
    x0, v0, times = rng.standard_normal(n), rng.standard_normal(n), np.linspace(0, 3, 31)
    exact, coupled = modes.evolve(mass, stiffness, x0, v0, times), modes.integrate(mass, stiffness, x0, v0, times, 400)
    assert abs(exact - coupled).max() < 1e-4 * abs(exact).max()
    with pytest.raises(ValueError):
        modes.normal_modes(mass, -stiffness)


@pytest.mark.parametrize("n", [2, 4])
def test_modes_are_found_from_motion_alone(n):
    mass, stiffness = system(n, 10 + n)
    omega, shapes = modes.normal_modes(mass, stiffness)
    rng = np.random.default_rng(n)
    times = np.arange(200) * 0.05
    motion = modes.evolve(mass, stiffness, rng.standard_normal(n), rng.standard_normal(n), times)
    found, coordinates, verdict = modes.discover(times, motion)
    assert verdict.status == "measured" and np.allclose(found, omega, rtol=1e-7)
    for i in range(n):                                   # same directions, up to scale
        cosine = coordinates[:, i] @ shapes[:, i] / np.linalg.norm(coordinates[:, i]) / np.linalg.norm(shapes[:, i])
        assert abs(abs(cosine) - 1) < 1e-6
    single = modes.evolve(mass, stiffness, shapes[:, 0], np.zeros(n), times)      # one mode only
    assert not modes.discover(times, single)[2].ok
    damped = (np.exp(-0.1 * times) * np.cos(times))[:, None]
    assert not modes.discover(times, damped)[2].ok


def test_power_formula_matches_the_motion():
    rng = np.random.default_rng(0)
    for _ in range(20):
        kc, a, b, w = rng.uniform(0.2, 3, 4)
        phi = rng.uniform(-np.pi, np.pi)
        assert abs(transfer.measured_power(kc, a, b, w, phi) - transfer.mean_power(kc, a, b, w, phi)) < 1e-10
    degrees = np.array([-90, -45, 0, 45, 90, 180])
    table = transfer.mean_power(2.0, 1.0, 1.0, 1.0, np.radians(degrees))
    assert np.allclose(table, [-1, -0.7071067811865476, 0, 0.7071067811865476, 1, 0], atol=1e-12)


def test_direction_of_energy_flow_needs_the_signed_phase():
    inputs, power = transfer.observations()
    rows = transfer.select_law(inputs, power)
    assert rows[0]["law"] == "K A B w sin(phi)" and rows[0]["error"] < 1e-9
    assert abs(rows[0]["constant"] - 0.7 / 2) < 1e-9
    verdict = transfer.needs_signed_phase(rows)
    assert verdict.status == "measured" and verdict.error > 0.5
    noisy = transfer.select_law(*transfer.observations(noise=0.05, seed=1))
    assert noisy[0]["law"] == "K A B w sin(phi)"
    # If only positive lags were ever observed, the data cannot show that the sign matters.
    (a, b, w, phi), _ = transfer.observations(seed=2)
    forward = np.abs(phi)
    one_sided = transfer.select_law((a, b, w, forward), transfer.mean_power(0.7, a, b, w, forward))
    assert not transfer.needs_signed_phase(one_sided).ok


def test_complex_amplitudes_give_the_same_quantity_exactly():
    assert transfer.identity().status == "proved"
    a, b, c, d = Fraction(3, 7), Fraction(-2, 5), Fraction(1, 3), Fraction(4, 9)
    z1, z2 = complex(a, b), complex(c, d)
    assert abs(float(transfer.im_product(a, b, c, d)) - (z1 * z2.conjugate()).imag) < 1e-15


def spring(stiffness):
    def pair(x, t):
        pull = stiffness * (x[1] - x[0])
        drive = 0.5 * np.sin(2 * t)                       # an internal actuator pushing the two apart
        return [[0.0, pull - drive], [-pull + drive, 0.0]]
    return pair


def test_internal_energy_flow_is_not_thrust():
    none = lambda x, t: [0.0, 0.0]
    run = conservation.simulate([1.0, 2.0], spring(3.0), none, [0.0, 1.0], [0.0, 0.0], 1e-3, 20000)
    assert conservation.momentum_account(run).status == "measured"
    assert abs((run["v"] * run["masses"]).sum(axis=1)).max() < 1e-12       # the centre of mass never moves
    # ... yet energy flows between the parts: the work of body 1 on body 0 is body 0's kinetic energy.
    gained = 0.5 * 1.0 * run["v"][-1, 0] ** 2
    assert gained > 1e-3 and 0.5 * 1.0 * (run["v"][:, 0] ** 2).max() > 0.1
    assert abs(conservation.power_between(run, 0, 1, spring(3.0)) * run["t"][-1] - gained) < 1e-3
    gravity = lambda x, t: [-9.81 * 1.0, -9.81 * 2.0]
    falling = conservation.simulate([1.0, 2.0], spring(3.0), gravity, [0.0, 1.0], [0.0, 0.0], 1e-3, 2000)
    assert conservation.momentum_account(falling).status == "measured"
    assert abs((falling["v"][-1] * falling["masses"]).sum() + 9.81 * 3.0 * 2.0) < 1e-9


def test_conservation_residuals_shrink_as_the_method_says_they_should():
    def pair(x, t):
        pull = 3.0 * (x[1] - x[0])
        return [[0.0, pull], [-pull, 0.0]]

    none = lambda x, t: [0.0, 0.0]
    potential = lambda x: 1.5 * (x[1] - x[0]) ** 2
    runs = [conservation.simulate([1.3, 2.1], pair, none, [0.0, 1.0], [0.3, -0.1], dt, int(round(4 / dt)))
            for dt in (4e-3, 2e-3)]
    drift = [conservation.energy_drift(run, potential) for run in runs]
    assert 0 < drift[1] < drift[0] < 1e-4
    assert abs(conservation.observed_order(*drift) - 2) < 0.05              # velocity Verlet is second order
    wave = conservation.poynting_residual(points=500), conservation.poynting_residual(points=1000)
    assert abs(conservation.observed_order(*wave) - 2) < 0.05               # so are central differences
    start = (1.3 * 0.0 + 2.1 * 1.0) / 3.4
    drifting = conservation.centre_of_mass(runs[1])                           # total momentum 1.3 * 0.3 - 2.1 * 0.1
    assert abs(drifting[0] - start) < 1e-15
    assert abs(drifting[-1] - start - (1.3 * 0.3 - 2.1 * 0.1) / 3.4 * runs[1]["t"][-1]) < 1e-12


def test_a_one_sided_internal_force_is_caught():
    lopsided = lambda x, t: [[0.0, 1.0], [0.5, 0.0]]     # body 1 pushes body 0 without being pushed back as hard
    run = conservation.simulate([1.0, 1.0], lopsided, lambda x, t: [0.0, 0.0], [0.0, 1.0], [0.0, 0.0], 1e-3, 1000)
    verdict = conservation.momentum_account(run)
    assert verdict.status == "refuted" and verdict.witness["third_law"] == 1.5
    assert abs(verdict.witness["drift"] - 1.5) < 1e-9
    assert conservation.third_law([[0, 2], [-2, 0]]) == 0


def test_radiation_carries_momentum_energy_over_c():
    assert abs(conservation.photon_thrust(1000.0) - 3.3356e-6) < 1e-9
    assert conservation.poynting_residual() < 1e-4
    x = np.linspace(-5.0, 5.0, 4001)
    pulse = 3.0e4 * np.exp(-x ** 2) * np.cos(40 * x)                     # volts per metre
    energy, momentum = conservation.pulse_energy_and_momentum(pulse, x[1] - x[0], area=0.01)
    assert energy > 0 and abs(momentum * conservation.C / energy - 1) < 1e-12


def test_leaving_the_field_out_looks_like_a_force_without_a_reaction():
    energy, gap, mass = 1000.0, 1.0, 2.0                                 # one kilojoule across one metre
    account = conservation.light_exchange(energy, gap)
    assert abs(account["impulse"] - 3.3356e-6) < 1e-9 and abs(account["flight_seconds"] - 3.3356e-9) < 1e-12
    before, sent, flying, arrived, after = account["rows"]
    assert before["bodies_only"] == 0 and after["bodies_only"] == 0
    assert sent["bodies_only"] == flying["bodies_only"] == -account["impulse"]         # only the emitter has moved
    assert all(row["total"] == 0 for row in account["rows"])            # the field holds the difference
    # While the pulse flies the box recoils; it stops when the pulse lands. The two accounts of how far agree.
    recoil_speed = account["impulse"] / mass
    assert abs(recoil_speed * account["flight_seconds"] - conservation.box_shift(energy, gap, mass)) < 1e-30
    assert conservation.box_shift(energy, gap, mass) < 1e-14            # metres, for a kilojoule moved one metre
