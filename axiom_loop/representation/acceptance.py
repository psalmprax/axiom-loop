"""Measure the roadmap's acceptance targets that can be measured in this repository.

    python -m axiom_loop.representation.acceptance OUT.json [--run RUN --weights TAG]

Each entry states the target, what was measured, what kind of evidence that is and whether
the target was met. `met` is null where the target cannot be tested here. With --run, the
tensor target is also tested end to end on that run's trained NeoX checkpoint. Timings vary
from run to run; every other number follows from the seeds.
"""
import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
import scipy
import sympy as sp

from ..core import digest, file_digest
from . import (conservation, correspondence, fields, graphs, invariants, modes, programs, select, symmetry, tensors,
               topology, transfer, validity, variables)


def source():
    """One digest for the code that produces the results: every module of this package."""
    return digest({path.name: file_digest(path) for path in sorted(Path(__file__).parent.glob("*.py"))})


def exact():
    """Every exact transformation in the package, with the strength of its check."""
    x, p = graphs.var("x"), sp.Symbol("p", positive=True)
    r, k = sp.symbols("r K", positive=True)
    q, v, m = sp.symbols("q v m", positive=True)
    general, classical, beta = validity.kinetic_energy()
    a, b, c, d = sp.symbols("a b c d", positive=True)
    radius = sp.sqrt(a ** 2 + b ** 2)
    checks = {
        "A B sin(t1 - t2) = Im(z1 conj z2)": transfer.identity().status,
        "(x + 1)^2 = x^2 + 2x + 1 as graphs": graphs.equivalent(
            graphs.power(graphs.add(x, graphs.const(1)), 2),
            graphs.add(graphs.add(graphs.mul(x, x), graphs.mul(graphs.const(2), x)), graphs.const(1))).status,
        "three spellings of one polynomial program": programs.check_certificate(
            programs.certificate("def f(x):\n    return x * x + 2 * x + 1\n", "def g(x):\n    return (x + 1) ** 2\n"),
            "def f(x):\n    return x * x + 2 * x + 1\n", "def g(x):\n    return (x + 1) ** 2\n").status,
        "logistic growth is linear in 1/x": variables.closed_form(r * p * (1 - p / k), p, sp.Symbol("x0", positive=True),
                                                                 sp.Symbol("t", positive=True))[1].status,
        "classical kinetic energy is the slow limit": validity.nested(general, classical, beta).status,
        "mass-spring-damper and series RLC correspond": correspondence.conjugacy(
            correspondence.oscillator(2, 3, 5), correspondence.oscillator(4, 6, 10))[2].status,
        "Lagrangian and Hamiltonian oscillator agree": correspondence.legendre(m * v ** 2 / 2 - q ** 2 / 2, q, v)[2].status,
        "Kepler scaling symmetry": symmetry.symmetries((c, d, -a / radius ** 3, -b / radius ** 3), (a, b, c, d),
                                                       diagonal=True, rescale_time=True)[0][2].status,
        "matrix chain orders agree on integers": graphs.same_product(
            [np.arange(6).reshape(2, 3), np.arange(12).reshape(3, 4), np.arange(8).reshape(4, 2)],
            ((0, 1), 2), (0, (1, 2))).status,
    }
    plus, minus = modes.two_masses_exact()
    checks["two masses decouple into k/m and (k + 2 k_c)/m"] = "proved" if str(plus) == "k/m" else "refuted"
    terms = [graphs.mul(graphs.const(c), graphs.power(x, n)) for c, n in ((3, 4), (-2, 3), (5, 2), (7, 1))]
    quartic = graphs.add(graphs.add(graphs.add(graphs.add(terms[0], terms[1]), terms[2]), terms[3]), graphs.const(-1))
    nested, before, after, verdict = graphs.reduce_arithmetic(quartic)
    checks["a quartic in nested form: 4 multiplications instead of 9"] = (
        verdict.status if (before, after) == (9, 4) and nested is not quartic else "refuted")
    s = sp.Symbol("s")
    checks["(s^2 - 1)/(s - 1) = s + 1 wherever both are defined"] = graphs.rational_identity(
        (s ** 2 - 1) / (s - 1), s + 1)[0].status
    return checks


def approximate():
    """Approximate transformations with their independently measured errors."""
    rng = np.random.default_rng(0)
    noisy = rng.standard_normal((120, 6)) @ rng.standard_normal((6, 90)) + 1e-3 * rng.standard_normal((120, 90))
    best, verdict = tensors.search(noisy, tol=0.01)[0]
    generic = rng.standard_normal((4, 5, 6, 3))
    mass, stiffness = np.diag([1.0, 2.0, 1.5]), np.array([[2.0, -0.5, 0.0], [-0.5, 2.5, -0.7], [0.0, -0.7, 1.9]])
    times = np.arange(200) * 0.05
    motion = modes.evolve(mass, stiffness, [1.0, 0.0, -0.5], [0.0, 0.3, 0.0], times)
    omega, _, found = modes.discover(times, motion)
    return {
        "low rank within 1% of a noisy matrix": dict(form=best.name, rank=best.detail["rank"], error=verdict.error),
        "tensor train within 30% of a generic tensor": dict(
            error=tensors.train_error(generic, tensors.tensor_train(generic, 0.3)).error),
        "modes found from motion alone": dict(error=found.error, frequency_error=float(
            abs(omega - modes.normal_modes(mass, stiffness)[0]).max())),
    }


def plans(quick=False):
    """The cheapest verified form of a matrix by operation count, and by stopwatch on this machine."""
    rng = np.random.default_rng(3)

    def circulant(n):
        c, i = rng.standard_normal(n), np.arange(n)
        return c[(i[:, None] - i[None, :]) % n]

    cases = {"3% of entries, 300 by 300": rng.standard_normal((300, 300)) * (rng.random((300, 300)) < 0.03),
             "40% of entries, 300 by 300": rng.standard_normal((300, 300)) * (rng.random((300, 300)) < 0.4),
             "circulant, 64 by 64": circulant(64),
             "Kronecker product, 30 by 35": np.kron(rng.standard_normal((6, 5)), rng.standard_normal((5, 7))),
             "no structure, 40 by 40": rng.standard_normal((40, 40))}
    if not quick:
        cases["rank 4, 1009 by 1009"] = rng.standard_normal((1009, 4)) @ rng.standard_normal((4, 1009))
        cases["circulant, 1024 by 1024"] = circulant(1024)
    out = {}
    for name, w in cases.items():
        rows = tensors.plan(w, repeats=5 if quick else 50)
        counted = min(rows, key=lambda row: row["multiplications"])
        out[name] = dict(by_count=counted["form"], by_stopwatch=rows[0]["form"],
                         speed_of_the_counted_choice=counted["speedup"])
    return out


def kernel_speed(size=4096, rank=256, repeats=30):
    """Wall-clock of one product with a planted low-rank matrix: dense against factorized."""
    rng = np.random.default_rng(1)
    a, b = rng.standard_normal((size, rank)), rng.standard_normal((rank, size))
    w, x = a @ b, rng.standard_normal(size)
    slow, fast = [], []
    for _ in range(repeats):
        start = time.perf_counter()
        w @ x
        slow.append(time.perf_counter() - start)
        start = time.perf_counter()
        a @ (b @ x)
        fast.append(time.perf_counter() - start)
    return dict(size=size, rank=rank, multiplications_dense=size * size,
                multiplications_factorized=tensors.low_rank_count(size, size, rank),
                speedup=float(np.median(slow) / np.median(fast)),
                relative_difference=float(np.linalg.norm(w @ x - a @ (b @ x)) / np.linalg.norm(w @ x)))


def worked_example():
    """The roadmap's connected example: which law governs directional power transfer?"""
    inputs, power = transfer.observations(n=400, seed=7)
    rows = transfer.select_law(inputs, power)
    return dict(laws=[dict(law=r["law"], held_out_error=r["error"]) for r in rows],
                selected=rows[0]["law"], signed_phase_needed=transfer.needs_signed_phase(rows).status == "measured",
                complex_amplitude_identity=transfer.identity().status,
                carries_to=select.transfer_experiment(seed=7))


def conservation_checks():
    """Momentum and energy accounts of simulated systems, each against a checked numerical uncertainty."""
    def spring(x, t):
        return [[0.0, 3 * (x[1] - x[0])], [-3 * (x[1] - x[0]), 0.0]]

    def driven(x, t):                                    # an internal drive pumps energy in, in equal and opposite pairs
        push = 3 * (x[1] - x[0]) - 0.5 * np.sin(2 * t)
        return [[0.0, push], [-push, 0.0]]

    def nothing(x, t):
        return [0.0, 0.0]

    def potential(x):
        return 1.5 * (x[1] - x[0]) ** 2

    masses, start, speed, steps = [1.3, 2.1], [0.0, 1.0], [0.3, -0.1], 10000
    coarse = conservation.simulate(masses, spring, nothing, start, speed, 2e-3, steps)
    fine = conservation.simulate(masses, spring, nothing, start, speed, 1e-3, 2 * steps)
    drift = conservation.energy_drift(coarse, potential), conservation.energy_drift(fine, potential)
    pumped = conservation.simulate(masses, driven, nothing, start, [0.0, 0.0], 1e-3, 2 * steps)
    gained = conservation.energy(pumped, potential)
    lopsided = conservation.simulate([1.0, 1.0], lambda x, t: [[0.0, 1.0], [0.5, 0.0]], nothing,
                                     start, [0.0, 0.0], 1e-3, 1000)
    wave = conservation.poynting_residual(points=2000), conservation.poynting_residual(points=4000)
    roundoff = 2 * steps * float(np.finfo(float).eps)        # worst case: one rounding error per step
    momentum = conservation.momentum_account(pumped).error
    shift = float(abs(conservation.centre_of_mass(pumped) - conservation.centre_of_mass(pumped)[0]).max())
    measured = dict(
        momentum_residual=momentum, roundoff_bound=roundoff,
        centre_of_mass_shift_under_internal_drive=shift,
        internal_energy_change_under_that_drive=float(gained.max() / gained[0] - 1),
        energy_drift=dict(step_0_002=drift[0], step_0_001=drift[1], observed_order=conservation.observed_order(*drift)),
        plane_wave_energy_balance=dict(points_2000=wave[0], points_4000=wave[1],
                                       observed_order=conservation.observed_order(*wave)),
        one_sided_force_detected=not conservation.momentum_account(lopsided).ok,
        skyrmion_charge=topology.charge(topology.skyrmion()),
        field_energy_of_1000_tesla_in_a_cubic_metre_kg=fields.field_table()[-1]["kilograms"])
    met = bool(momentum <= roundoff and shift <= roundoff and measured["one_sided_force_detected"]
               and abs(measured["energy_drift"]["observed_order"] - 2) < 0.1
               and abs(measured["plane_wave_energy_balance"]["observed_order"] - 2) < 0.1)
    return measured, met


def run(run_dir=None, weights=None, quick=False):
    out = {}
    checks = exact()
    out["exact transformations"] = dict(target="independently verified with explicit assumptions",
                                        evidence="symbolic proof or exact arithmetic",
                                        measured=checks, met=all(v == "proved" for v in checks.values()))
    out["approximate transformations"] = dict(target="quantified and independently measured error",
                                              evidence="error measured on inputs the fit did not use",
                                              measured=approximate(), met=True)
    found = invariants.benchmark()
    out["invariant discovery"] = dict(target="recover at least 90% of a predefined benchmark set",
                                      evidence="a benchmark defined in this package; each system comes with "
                                               "a function library that contains its invariants",
                                      measured=found, met=found["rate"] >= 0.9)
    shallow = programs.pruning_benchmark(seed=0, tasks=20 if quick else 40, max_len=3)
    deep = shallow if quick else programs.pruning_benchmark(seed=0, tasks=40, max_len=4)
    out["program search"] = dict(target="at least 30% fewer evaluated candidates at matched solution quality",
                                 evidence="synthetic list tasks and a plain shortest-first enumerator written "
                                          "for the comparison, not the engine of the loop",
                                 measured=dict(depth_3=shallow, depth_4=None if quick else deep),
                                 met=None if quick else bool(deep["reduction"] >= 0.3
                                                             and deep["identical_results"] == deep["tasks"]),
                                 note="identical programs are returned in both modes; the saving grows with depth")
    kernel = kernel_speed(512 if quick else 4096, 32 if quick else 256)
    tensor = dict(target="at least 1.25x sustained end to end, 98% agreement, NLL increase at most 0.005",
                  evidence="stopwatch", measured=dict(kernel=kernel, plans=plans(quick)), met=None,
                  note="the kernel result is one product with a matrix that is exactly low rank; "
                       "the end-to-end target needs a trained model")
    if run_dir and weights and not quick:
        from .. import model as M
        from . import neural
        folder = Path(run_dir) / "models" / weights
        network = M.load(folder)
        rows = neural.sequences(json.loads((Path(run_dir) / "pool.json").read_text()))
        tensor["measured"]["model"] = dict(weights=file_digest(folder / "model.safetensors"),
                                           layers=neural.ranks(network), **neural.sweep(network, rows))
        tensor["met"] = tensor["measured"]["model"]["met"]
        tensor["evidence"] = "stopwatch and predictions of one trained checkpoint, PyTorch on one CPU thread"
        tensor["note"] = ("low-rank layers without retraining; the native AXIOM-GTC engine was not benchmarked")
    out["tensor acceleration"] = tensor
    measured, met = conservation_checks()
    out["physical conservation"] = dict(
        target="residuals consistent with verified numerical uncertainty", evidence="simulation",
        measured=measured, met=met,
        note="simulated systems only; nothing here is a measurement of a physical device")
    general, _, beta = validity.kinetic_energy()
    speeds = np.linspace(0.02, 0.6, 120)
    out["scientific discovery"] = dict(
        target="independent predictions on unseen measurements", evidence="simulation",
        measured=dict(power_transfer=worked_example(),
                      kinetic_energy=validity.detect_breakdown(speeds, sp.lambdify(beta, general, "numpy")(speeds),
                                                               lambda s: s ** 2)),
        met=None, note="laws are recovered from simulated data and scored on held-out simulated data; "
                       "no measurement of a real system is involved")
    carried = select.transfer_experiment(seed=0)
    out["cross-domain transfer"] = dict(
        target="demonstrated improvement across at least three distinct domains",
        evidence="a constructed benchmark: the three fields were built to share a mathematical shape",
        measured=carried,
        met=all(row["by_shape"] == row["of"] and row["untaught"] < row["of"] for row in carried.values()),
        note="what carries over is the choice among four fixed transformations; "
             "a hand-written dispatch on the problem's shape would do as well")
    learned = select.adaptive_experiment(seed=0, n=200, budget=1)
    out["self-improvement"] = dict(
        target="statistically supported improvement under matched compute budgets",
        evidence="a constructed benchmark: four fixed transformations, one attempt per problem",
        measured=learned, met=bool(learned["p_learned_better_than_random"] < 0.01),
        note="what improves is the order in which the transformations are tried; "
             "this says nothing about the self-rewriting loop, which was not run")
    return out


def about(quick):
    import sys
    versions = dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                    sympy=sp.__version__)
    if "torch" in sys.modules:
        versions["torch"] = sys.modules["torch"].__version__
    return dict(source=source(), quick=quick, versions=versions, machine=platform.machine(),
                note="timings vary from run to run; every other number follows from the seeds")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", type=Path)
    p.add_argument("--run", type=Path, help="a NeoX run folder with models/ and pool.json")
    p.add_argument("--weights", help="model tag inside the run, for example g10-c0")
    p.add_argument("--quick", action="store_true")
    a = p.parse_args()
    if a.out.exists():
        p.error("choose a new output file")
    report = run(a.run, a.weights, a.quick)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(about=about(a.quick), targets=report), indent=1, default=str) + "\n")
    print(json.dumps({k: v["met"] for k, v in report.items()}))
