"""Directional energy flow between two coupled oscillators (workstreams W05 and W06).

With x1 = A cos(wt) and x2 = B cos(wt - phi) joined by a spring k_c, the mean power the
coupling delivers to the second oscillator is k_c A B w sin(phi) / 2. Its sign is the sign
of the phase lag, so amplitudes and an unsigned phase difference cannot predict the
direction. `select_law` shows that from data, and `im_product` is the same quantity in
complex amplitudes without any trigonometry.

Energy flowing from one part of a system to another is not a net force on the system.
See conservation.py for the momentum account.
"""
import numpy as np
import sympy as sp

from .verdict import Verdict


def mean_power(kc, a, b, omega, phi):
    """Mean power from oscillator 1 into oscillator 2."""
    return kc * a * b * omega * np.sin(phi) / 2


def measured_power(kc, a, b, omega, phi, periods=3, samples=3000):
    """The same quantity taken from the motion itself: the average of force times velocity."""
    t = np.linspace(0.0, periods * 2 * np.pi / omega, samples, endpoint=False)
    x1, x2 = a * np.cos(omega * t), b * np.cos(omega * t - phi)
    v2 = -b * omega * np.sin(omega * t - phi)
    return float(np.mean(-kc * (x2 - x1) * v2))


# Candidate laws, each with one free constant. The second entry says whether the law uses the sign of the phase.
CANDIDATES = {
    "K A B": (lambda a, b, w, phi: a * b, False),
    "K A B w": (lambda a, b, w, phi: a * b * w, False),
    "K A B w cos(phi)": (lambda a, b, w, phi: a * b * w * np.cos(phi), False),
    "K A B w sin|phi|": (lambda a, b, w, phi: a * b * w * np.sin(np.abs(phi)), False),
    "K A B w sin(phi)": (lambda a, b, w, phi: a * b * w * np.sin(phi), True),
}


def observations(n=400, kc=0.7, seed=0, noise=0.0):
    """Measured mean power for random amplitudes, frequencies and signed phase lags."""
    rng = np.random.default_rng(seed)
    a, b = rng.uniform(0.5, 2.0, n), rng.uniform(0.5, 2.0, n)
    w, phi = rng.uniform(1.0, 5.0, n), rng.uniform(-np.pi, np.pi, n)
    power = np.array([measured_power(kc, *row) for row in zip(a, b, w, phi)])
    return (a, b, w, phi), power + noise * rng.standard_normal(n) * np.abs(power).mean()


def select_law(inputs, power, candidates=CANDIDATES):
    """Fit each candidate's constant on the first half and score it on the second.

    Returns rows sorted by held-out error (root mean square, relative to the spread of the data)."""
    half = len(power) // 2
    rows = []
    for name, (law, signed) in candidates.items():
        basis = law(*inputs)
        constant = float(basis[:half] @ power[:half] / (basis[:half] @ basis[:half]))
        left = power[half:] - constant * basis[half:]
        rows.append(dict(law=name, constant=constant, signed_phase=signed,
                         error=float(np.sqrt(np.mean(left ** 2)) / np.std(power[half:]))))
    return sorted(rows, key=lambda r: r["error"])


def needs_signed_phase(rows, tol=1e-6) -> Verdict:
    """Does every law that explains the data use the sign of the phase?"""
    best = {flag: min((r["error"] for r in rows if r["signed_phase"] is flag), default=np.inf) for flag in (True, False)}
    if best[True] <= tol < best[False]:
        return Verdict("measured", "held-out error of the best law without the phase sign", float(best[False]))
    return Verdict("refuted", "a law without the phase sign fits as well, or no law fits", float(best[True]),
                   witness=best)


def im_product(a, b, c, d):
    """A B sin(theta1 - theta2) for z1 = a + ib and z2 = c + id: two multiplications, no phase extraction."""
    return b * c - a * d


def identity() -> Verdict:
    """Symbolic proof that A B sin(t1 - t2) = Im(z1 conj(z2)) = b c - a d."""
    A, B, t1, t2 = sp.symbols("A B theta1 theta2", real=True)
    a, b, c, d = A * sp.cos(t1), A * sp.sin(t1), B * sp.cos(t2), B * sp.sin(t2)
    left = sp.simplify(A * B * sp.sin(t1 - t2) - im_product(a, b, c, d))
    z1, z2 = a + sp.I * b, c + sp.I * d
    right = sp.simplify(sp.im(sp.expand(z1 * sp.conjugate(z2))) - im_product(a, b, c, d))
    if left == 0 and right == 0:
        return Verdict("proved", "symbolic identity for real amplitudes and phases")
    return Verdict("refuted", "symbolic identity", witness=(left, right))
