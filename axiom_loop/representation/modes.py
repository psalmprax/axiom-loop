"""Collective coordinates for linear systems (workstream W05).

M x'' = -K x decouples in the coordinates given by the generalized eigenvectors of (K, M).
`normal_modes` finds them from the matrices, `discover` from sampled motion alone, and
`evolve` uses them to replace a coupled integration by independent cosines.
"""
import numpy as np
from scipy.linalg import eigh
import sympy as sp

from .verdict import Verdict


def _matrices(mass, stiffness):
    m, k = np.asarray(mass, float), np.asarray(stiffness, float)
    if m.ndim == 1:
        m = np.diag(m)
    if m.shape != k.shape or m.shape[0] != m.shape[1] or not (np.allclose(m, m.T) and np.allclose(k, k.T)):
        raise ValueError("mass and stiffness must be symmetric matrices of one size")
    return m, k


def normal_modes(mass, stiffness):
    """Frequencies and mode shapes of M x'' = -K x. Columns of the result are M-orthonormal."""
    m, k = _matrices(mass, stiffness)
    squared, shapes = eigh(k, m)                     # raises if M is not positive definite
    if squared.min() < -1e-10 * max(1.0, abs(squared).max()):
        raise ValueError("the system is unstable: a mode has negative stiffness")
    return np.sqrt(np.clip(squared, 0.0, None)), shapes


def verify(mass, stiffness, shapes, tol=1e-9) -> Verdict:
    """Independent check: both matrices are diagonal in the proposed coordinates."""
    m, k = _matrices(mass, stiffness)
    worst = 0.0
    for matrix in (m, k):
        seen = shapes.T @ matrix @ shapes
        scale = max(abs(np.diag(seen)).max(), 1e-300)
        worst = max(worst, abs(seen - np.diag(np.diag(seen))).max() / scale)
    return Verdict("measured" if worst <= tol else "refuted",
                   "off-diagonal coupling left in mode coordinates, relative to the largest diagonal entry", worst)


def evolve(mass, stiffness, x0, v0, times, decomposition=None):
    """Exact motion from the mode coordinates: one cosine per mode instead of a coupled integration.

    Pass the result of `normal_modes` as `decomposition` to reuse it."""
    m, _ = _matrices(mass, stiffness)
    omega, shapes = decomposition if decomposition is not None else normal_modes(mass, stiffness)
    q0, p0 = shapes.T @ m @ np.asarray(x0, float), shapes.T @ m @ np.asarray(v0, float)
    t = np.asarray(times, float)[:, None]
    slow = omega < 1e-12
    swing = np.where(slow, t, np.sin(omega * t) / np.where(slow, 1.0, omega))
    return (q0 * np.cos(omega * t) + p0 * swing) @ shapes.T


def integrate(mass, stiffness, x0, v0, times, substeps=20):
    """The coupled description, for comparison: velocity Verlet on the full system."""
    m, k = _matrices(mass, stiffness)
    pull = np.linalg.solve(m, k)
    x, v = np.asarray(x0, float).copy(), np.asarray(v0, float).copy()
    out, last = [], float(times[0])
    for t in times:
        h = (t - last) / substeps
        for _ in range(substeps if h else 0):
            v -= 0.5 * h * (pull @ x)
            x += h * v
            v -= 0.5 * h * (pull @ x)
        out.append(x.copy())
        last = t
    return np.array(out)


def discover(times, positions):
    """Find the decoupling coordinates from uniformly sampled motion, without M or K.

    For x'' = -A x the samples obey x[n+1] - 2 x[n] + x[n-1] = -B x[n] exactly, where B shares
    A's eigenvectors and its eigenvalues are 2 (1 - cos(w h)). So the frequencies come out
    without discretization error. Returns (omega, shapes, verdict). Columns of `shapes` are
    the modes; inv(shapes) maps positions to collective coordinates.
    """
    t, x = np.asarray(times, float), np.asarray(positions, float)
    steps = np.diff(t)
    if x.ndim != 2 or len(t) != len(x) or len(t) < x.shape[1] + 2 or not np.allclose(steps, steps[0]):
        raise ValueError("need uniformly sampled positions, more samples than coordinates")
    h = steps[0]
    if np.linalg.matrix_rank(x[1:-1]) < x.shape[1]:
        return None, None, Verdict("refuted", "the motion does not excite every mode", 1.0)
    second = x[2:] - 2 * x[1:-1] + x[:-2]
    solution, *_ = np.linalg.lstsq(x[1:-1], -second, rcond=None)
    values, shapes = np.linalg.eig(solution.T)
    if abs(values.imag).max() > 1e-8 or values.real.min() < -1e-9 or values.real.max() > 4:
        return None, None, Verdict("refuted", "the motion is not a sum of undamped linear modes at this sampling",
                                   float(abs(values.imag).max()))
    order = np.argsort(values.real)
    values, shapes = values.real[order], shapes.real[:, order]
    omega = np.arccos(np.clip(1 - values / 2, -1, 1)) / h
    q = x @ np.linalg.inv(shapes).T                  # each column should now swing at one frequency
    residual = q[2:] - 2 * q[1:-1] + q[:-2] + values * q[1:-1]
    error = float(abs(residual).max() / max(abs(q).max(), 1e-300))
    return omega, shapes, Verdict("measured" if error <= 1e-6 else "refuted",
                                  "each collective coordinate obeys a single-frequency recurrence", error)


def two_masses_exact():
    """Symbolic proof for two equal masses: q+ and q- decouple with k/m and (k + 2 kc)/m."""
    m, k, kc = sp.symbols("m k k_c", positive=True)
    stiffness = sp.Matrix([[k + kc, -kc], [-kc, k + kc]])
    change = sp.Matrix([[1, 1], [1, -1]]) / sp.sqrt(2)
    seen = sp.simplify(change.T * stiffness * change / m)
    assert seen[0, 1] == 0 and seen[1, 0] == 0
    return sp.simplify(seen[0, 0]), sp.simplify(seen[1, 1])
