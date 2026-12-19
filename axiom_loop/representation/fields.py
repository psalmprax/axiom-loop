"""Consistency calculators for field energy, energy conditions and vacuum energy (W18, W19).

These check proposals; they are not mechanisms. They answer three questions with numbers:
how much does field energy weigh, does a proposed source of gravity satisfy the energy
conditions that the positive energy theorem assumes, and how large is the one well
established negative energy density, the Casimir effect. `screen` puts a proposed mechanism
through the momentum, energy-condition and weight checks at once. Positive field energy
adds weight. Nothing here, and nothing in the cited literature, gives a route to lift.
"""
import numpy as np

MU0 = 1.25663706212e-6
EPS0 = 8.8541878128e-12
C = 299_792_458.0
G = 6.67430e-11
HBAR = 1.054571817e-34
STANDARD_GRAVITY = 9.80665


def magnetic_energy(b_tesla, volume=1.0):
    """Energy of a uniform magnetic field, in joules."""
    return b_tesla ** 2 / (2 * MU0) * volume


def mass_equivalent(energy):
    return energy / C ** 2


def field_table(fields=(1.0, 10.0, 100.0, 1000.0), volume=1.0):
    """Field strength, stored energy and the mass that energy weighs."""
    return [dict(tesla=b, joules=magnetic_energy(b, volume), kilograms=mass_equivalent(magnetic_energy(b, volume)))
            for b in fields]


def added_weight(energy):
    """Newtons added to a device's weight by storing this much field energy. Always positive."""
    return mass_equivalent(energy) * STANDARD_GRAVITY


def pull_of_energy(energy, distance):
    """Gravitational acceleration toward this much energy at a distance, in the Newtonian limit."""
    return G * mass_equivalent(energy) / distance ** 2


def magnetic_stress(b_tesla):
    """Energy density and principal pressures of a magnetic field: tension along it, pressure across it."""
    u = b_tesla ** 2 / (2 * MU0)
    return u, (-u, u, u)


def energy_conditions(density, pressures):
    """Pointwise energy conditions for a source with this density and these principal pressures."""
    p = np.asarray(pressures, float)
    null = bool((density + p >= 0).all())
    return dict(null=null, weak=bool(density >= 0 and null), dominant=bool((density >= np.abs(p)).all()),
                strong=bool(null and density + p.sum() >= 0))


def casimir(separation):
    """Ideal parallel plates: energy per area, pressure (negative means attraction) and energy density."""
    energy = -np.pi ** 2 * HBAR * C / (720 * separation ** 3)
    return dict(energy_per_area=energy, pressure=-np.pi ** 2 * HBAR * C / (240 * separation ** 4),
                energy_density=energy / separation)


def casimir_work(area, start, end):
    """Energy released when ideal plates of this area move from one separation to another, in joules.

    The energy depends only on the separation, so any cycle that returns to its starting
    separation releases nothing: the plates give this energy once and take it back to reopen."""
    return area * (casimir(start)["energy_per_area"] - casimir(end)["energy_per_area"])


def screen(thrust=0.0, radiated_power=0.0, ejected_momentum_rate=0.0, external_force=0.0,
           energy_density=None, pressures=(0.0, 0.0, 0.0), stored_energy=0.0, weight_change=None):
    """Check a proposed mechanism against known constraints. SI units.

    thrust                  the steady force the device is claimed to produce
    radiated_power          power leaving the device as radiation
    ejected_momentum_rate   momentum per second carried off by ejected mass
    external_force          force supplied from outside: supports, the ground, an outside field
    energy_density, pressures   the source of gravity the proposal relies on, if it relies on one
    stored_energy, weight_change   energy stored in the device and the claimed change of its weight

    Returns dict(consistent, findings). Each finding names a constraint the proposal would have
    to break. An empty list does not make a proposal true; it only passed these checks."""
    findings = []
    supplied = radiated_power / C + abs(ejected_momentum_rate) + abs(external_force)
    if abs(thrust) > supplied * (1 + 1e-12):
        findings.append(dict(constraint="momentum conservation", shortfall_newtons=abs(thrust) - supplied,
                             detail="the thrust exceeds what radiation, ejected mass and outside forces can supply; "
                                    "forces inside a closed device cancel in pairs"))
    if energy_density is not None:
        failed = [name for name, holds in energy_conditions(energy_density, pressures).items() if not holds]
        if failed:
            findings.append(dict(constraint="energy conditions", violated=failed,
                                 detail="the positive energy theorem assumes the dominant energy condition; "
                                        "a source that breaks it lies outside the theorem and outside known bulk matter"))
    if weight_change is not None:
        expected = added_weight(stored_energy)
        if abs(weight_change - expected) > 1e-9 * max(abs(weight_change), abs(expected), 1e-300):
            findings.append(dict(constraint="weight of stored energy", expected_newtons=expected,
                                 detail="stored energy adds weight equal to its mass equivalent times g; "
                                        "it cannot make the device lighter"))
    return dict(consistent=not findings, findings=findings)


def regularized_mode_sum(cutoff):
    """sum n exp(-cutoff n) minus its continuum value 1/cutoff^2. Tends to -1/12 as the cutoff is removed.

    This is the finite part behind the Casimir energy of a field on an interval of length a:
    E = (pi hbar c / (2 a)) * (-1/12) = -pi hbar c / (24 a)."""
    e = np.exp(-cutoff)
    return float(e / (1 - e) ** 2 - 1 / cutoff ** 2)
