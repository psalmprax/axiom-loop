"""The law tools on published measurements instead of simulations.

Two data sets, stored with their sources in data/measurements.json.

Orbits: distance and period of the Sun's planets, Jupiter's four large moons and eight of
Saturn's. A power law is fitted on the four inner planets only. It then has to predict the
five outer bodies, and its exponent, with one moon to set the constant, the moons of two
other systems. The exponent is also compared with the one that the scaling symmetry of
the inverse-square equations of motion gives without any data.

Electrons: speed against kinetic energy for five accelerator runs. The classical and the
relativistic law are compared with the measurements and with each other.

Both laws are long known. These checks show that the tools predict measurements they have
not seen; they discover nothing.
"""
from fractions import Fraction
import json
from pathlib import Path

import numpy as np
import sympy as sp

from . import correspondence, symmetry

DATA = Path(__file__).with_name("data") / "measurements.json"


def load():
    return json.loads(DATA.read_text())


def power_law(distance, period):
    """Least squares in logarithms: period = constant * distance ** exponent."""
    slope, intercept = np.polyfit(np.log(distance), np.log(period), 1)
    return float(slope), float(np.exp(intercept))


def scaling_exponent():
    """The exponent that the equations of motion give with no data: orbits under an inverse-square
    pull keep their form when lengths grow by a factor and times by that factor to this power."""
    x, y, u, w = sp.symbols("x y u w", positive=True)
    radius = sp.sqrt(x ** 2 + y ** 2)
    found = symmetry.symmetries((u, w, -x / radius ** 3, -y / radius ** 3), (x, y, u, w), diagonal=True, rescale_time=True)
    for generator, rate, verdict in found:
        if generator[0, 0] != 0 and verdict.status == "proved":
            # Lengths scale with exponent G[0, 0]; the rate is how fast the clock runs, so times scale with minus it.
            return sp.nsimplify(-rate / generator[0, 0]), verdict
    return None, None


def orbits(train=4):
    """Fit on the Sun's first `train` planets; predict its other bodies and two other systems."""
    data = load()["orbits"]["systems"]
    names, distance, period = zip(*data["Sun"]["bodies"])
    distance, period = np.array(distance, float), np.array(period, float)
    exponent, constant = power_law(distance[:train], period[:train])
    simple = Fraction(exponent).limit_denominator(4)

    def held_out(power):
        scale = float(np.exp(np.mean(np.log(period[:train]) - power * np.log(distance[:train]))))
        return [float(scale * a ** power / t - 1) for a, t in zip(distance[train:], period[train:])]

    rivals = {str(Fraction(p).limit_denominator(4)): float(np.max(np.abs(held_out(p)))) for p in (1.0, 1.5, 2.0)}
    errors = held_out(float(simple))
    out = {"fitted_on": list(names[:train]), "fitted_exponent": exponent, "nearest_simple_exponent": str(simple),
           "predicted": {name: error for name, error in zip(names[train:], errors)},
           "largest_error_on_unseen_bodies": float(np.max(np.abs(errors))),
           "largest_error_of_rival_exponents": rivals, "other_systems": {}}
    for system in ("Jupiter", "Saturn"):
        moons, a, t = zip(*data[system]["bodies"])
        a, t = np.array(a, float), np.array(t, float)
        predicted = t[0] * (a[1:] / a[0]) ** float(simple)          # one moon sets the constant
        errors = predicted / t[1:] - 1
        out["other_systems"][system] = {"constant_from": moons[0], "own_fitted_exponent": power_law(a, t)[0],
                                        "predicted": {m: float(e) for m, e in zip(moons[1:], errors)},
                                        "largest_error": float(np.max(np.abs(errors)))}
    theory, verdict = scaling_exponent()
    out["exponent_from_the_scaling_symmetry"] = str(theory)
    out["symmetry_verdict"] = verdict.status if verdict else None
    out["measured_minus_symmetry"] = exponent - float(theory) if theory is not None else None
    return out


def electrons():
    """Which law do the measured electron speeds support?"""
    data = load()["electrons"]
    energy = np.array(data["kinetic_energy_mev"], float)
    measured = np.array(data["speed_squared_over_c_squared"], float)
    sigma = data["relative_error"] * measured
    rest = sp.Rational(str(data["electron_rest_energy_mev"]))       # exact, so that limits stay exact
    k = sp.Symbol("K", positive=True)
    laws = {"classical": 2 * k / rest, "relativistic": 1 - (1 + k / rest) ** -2}
    out = {"runs": len(energy), "laws": {}}
    for name, law in laws.items():
        predicted = sp.lambdify(k, law, "numpy")(energy)
        z = (predicted - measured) / sigma
        out["laws"][name] = {"predicted": [float(p) for p in predicted], "largest_deviation_in_sigma": float(np.max(np.abs(z))),
                             "chi_square": float((z ** 2).sum()), "faster_than_light": int((predicted > 1).sum())}
    related = correspondence.relation(laws["classical"], laws["relativistic"], k, small=k, inputs=energy,
                                      noise=float(np.mean(sigma)))
    out["relation"] = {"number": related["number"], "relation": related["relation"],
                       "told_apart_by_these_measurements": bool(related["told_apart_by_these_measurements"]),
                       "separation_in_sigma": related["separation"], "most_telling_run_mev": related["most_telling_input"]}
    return out
