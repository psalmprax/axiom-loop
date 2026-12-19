"""Momentum and energy accounts (workstream W06).

A proposal that moves energy around inside a system does not move the system. These
checks make that explicit: total momentum changes only by the impulse of external forces,
internal forces must come in equal and opposite pairs, and the most thrust any closed
device can get from radiating power P without ejecting mass is P / c. Fields carry
momentum too: `light_exchange` shows the apparent force without a reaction that appears
when they are left out of the account, and `box_shift` the bounded displacement that
moving energy around inside a closed box can produce.
"""
import numpy as np

from .verdict import Verdict

C = 299_792_458.0
EPS0 = 8.8541878128e-12


def third_law(pair_forces) -> float:
    """Largest violation of F_ij = -F_ji in a matrix of pair forces (force on i from j)."""
    f = np.asarray(pair_forces, float)
    return float(abs(f + np.swapaxes(f, 0, 1)).max())


def simulate(masses, pair_force, external, x0, v0, dt, steps):
    """Velocity Verlet for bodies on a line. pair_force(x, t) gives the matrix of internal
    forces (force on i from j), external(x, t) the outside force on each body."""
    m = np.asarray(masses, float)
    x, v = np.array(x0, float), np.array(v0, float)

    def forces(t):
        inner, outer = np.asarray(pair_force(x, t), float), np.asarray(external(x, t), float)
        return inner.sum(axis=1), outer, third_law(inner)

    inner, outer, worst = forces(0.0)
    rows = [(0.0, x.copy(), v.copy(), inner.copy(), outer.copy())]
    for n in range(1, steps + 1):
        v += 0.5 * dt * (inner + outer) / m
        x += dt * v
        inner, outer, gap = forces(n * dt)
        v += 0.5 * dt * (inner + outer) / m
        worst = max(worst, gap)
        rows.append((n * dt, x.copy(), v.copy(), inner.copy(), outer.copy()))
    t, xs, vs, fi, fe = (np.array(col) for col in zip(*rows))
    return dict(t=t, x=xs, v=vs, internal=fi, external=fe, masses=m, third_law=worst)


def momentum_account(run, tol=1e-9) -> Verdict:
    """Total momentum must change by exactly the impulse of the external forces."""
    m, t = run["masses"], run["t"]
    momentum = (run["v"] * m).sum(axis=1)
    total = (run["internal"] + run["external"]).sum(axis=1)
    outside = run["external"].sum(axis=1)
    # Velocity Verlet advances momentum by the trapezoid rule, so these sums match it step for step.
    step = np.diff(t)
    impulse = np.concatenate([[0.0], np.cumsum(0.5 * step * (outside[1:] + outside[:-1]))])
    from_all = np.concatenate([[0.0], np.cumsum(0.5 * step * (total[1:] + total[:-1]))])
    scale = max(abs(momentum).max(), abs(m * run["v"]).max(), 1e-300)
    gap = float(abs(momentum - momentum[0] - impulse).max() / scale)
    bookkeeping = float(abs(momentum - momentum[0] - from_all).max() / scale)
    if bookkeeping > 1e-9:
        raise ValueError("the simulation does not follow its own forces")
    if gap <= tol and run["third_law"] <= tol * scale:
        return Verdict("measured", "momentum change minus external impulse, relative to the largest momentum", gap)
    return Verdict("refuted", "total momentum changed without an external impulse: "
                              "the internal forces are not equal and opposite", gap,
                   witness=dict(third_law=run["third_law"], drift=float(momentum[-1] - momentum[0] - impulse[-1])))


def centre_of_mass(run):
    """Position of the centre of mass at every step."""
    m = run["masses"]
    return (run["x"] * m).sum(axis=1) / m.sum()


def energy(run, potential):
    """Kinetic plus potential energy at every step."""
    return 0.5 * (run["masses"] * run["v"] ** 2).sum(axis=1) + np.array([potential(x) for x in run["x"]])


def energy_drift(run, potential):
    """Largest relative change of the total energy over the run."""
    total = energy(run, potential)
    return float(abs(total - total[0]).max() / abs(total[0]))


def observed_order(coarse, fine):
    """Order of accuracy seen when a step is halved: 2 for velocity Verlet and for central differences."""
    return float(np.log2(coarse / fine))


def power_between(run, i, j, pair_force):
    """Mean power that body j's force delivers to body i over the run."""
    work = [np.asarray(pair_force(x, t), float)[i, j] * v[i] for t, x, v in zip(run["t"], run["x"], run["v"])]
    return float(np.mean(work))


def photon_thrust(power_watts):
    """The largest thrust from radiating this power in one direction with nothing else leaving: P / c."""
    return power_watts / C


def pulse_energy_and_momentum(field, spacing, area=1.0):
    """Energy and momentum of a plane light pulse, from its sampled electric field.

    The energy density is eps0 E^2 (electric and magnetic halves together) and the momentum
    density is the energy flux over c^2, so the pulse carries its energy divided by c."""
    density = EPS0 * np.asarray(field, float) ** 2
    return float(density.sum() * spacing * area), float((density / C).sum() * spacing * area)


def light_exchange(energy, distance):
    """Momentum of two bodies and of the field while a pulse of light crosses from one to the other.

    The emitter recoils at once; the receiver is pushed only when the pulse arrives. In between
    the bodies' momenta do not add up to zero. The difference, energy / c, is in the field, and
    an account that leaves the field out sees a force without a reaction for distance / c
    seconds. With the field counted the total never changes."""
    impulse, flight = energy / C, distance / C
    rows = []
    for time in (-0.5 * flight, 0.0, 0.5 * flight, flight, 1.5 * flight):
        sent, arrived = time >= 0, time >= flight
        emitter, receiver = (-impulse if sent else 0.0), (impulse if arrived else 0.0)
        field = impulse if sent and not arrived else 0.0
        rows.append(dict(time=time, emitter=emitter, receiver=receiver, field=field,
                         bodies_only=emitter + receiver, total=emitter + receiver + field))
    return dict(impulse=impulse, flight_seconds=flight, rows=rows)


def box_shift(energy, length, mass):
    """How far a closed box moves when it carries energy from one end to the other inside itself.

    The shift is energy * length / (mass c^2). It is bounded by what the box can move around
    inside; the box ends at rest, so no sustained force acts on it."""
    return energy * length / (mass * C ** 2)


def poynting_residual(amplitude=1.0, wavelength=1.0, points=2000):
    """Energy balance of a plane wave in vacuum: du/dt + dS/dx should vanish everywhere."""
    k, omega = 2 * np.pi / wavelength, 2 * np.pi * C / wavelength
    x = np.linspace(0.0, wavelength, points, endpoint=False)
    h, dt = x[1] - x[0], 1e-4 / omega

    def density(t):
        return EPS0 * (amplitude * np.cos(k * x - omega * t)) ** 2      # electric plus magnetic halves

    def flux(t):
        return C * density(t)

    rate = (density(dt) - density(-dt)) / (2 * dt)
    divergence = (np.roll(flux(0.0), -1) - np.roll(flux(0.0), 1)) / (2 * h)
    return float(abs(rate + divergence).max() / abs(rate).max())
