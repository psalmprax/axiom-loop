"""Cheaper representations of a matrix or tensor (workstreams W07 and W13).

Each fit returns a representation with its stored coefficients and the multiplications one
product with a vector costs. `search` fits every family, measures each candidate's error on
fresh random vectors, independently of the fit, and orders the survivors by cost. A
representation is only cheaper when the structure is really there: a generic matrix stays
dense, and wall-clock gains also depend on memory access and library overheads, so `plan`
makes the final choice by stopwatch.
"""
from dataclasses import dataclass, field
import time
from typing import Callable

import numpy as np
from scipy.sparse import csr_matrix

from .verdict import Verdict


@dataclass
class Representation:
    name: str
    parameters: int
    multiplications: int
    apply: Callable = field(repr=False)
    detail: dict = field(default_factory=dict)


def dense(w):
    return Representation("dense", w.size, w.size, lambda x: w @ x)


def low_rank(w, tol=0.0):
    """W = A B with the smallest rank whose discarded singular values stay within tol (Frobenius, relative)."""
    u, s, vt = np.linalg.svd(w, full_matrices=False)
    tail = np.sqrt(np.concatenate([np.cumsum((s ** 2)[::-1])[::-1], [0.0]]))      # tail[r] = norm of s[r:]
    rank = int(np.argmax(tail <= max(tol, 1e-12) * tail[0]))
    cost = rank * sum(w.shape)
    if rank == 0 or cost >= w.size:
        return None
    a, b = u[:, :rank] * s[:rank], vt[:rank]
    return Representation("low rank", cost, cost, lambda x: a @ (b @ x), dict(rank=rank))


def kronecker(w, tol=0.0):
    """W = A (x) B for the cheapest split of the shape that fits (Van Loan and Pitsianis)."""
    m, n = w.shape
    best = None
    if w.size > 2_000_000:                             # one pass per split of the shape: keep the search affordable
        return None
    rng = np.random.default_rng(0)

    def nearly_rank_one(folded):
        """A cheap screen before the SVD: the images of two random vectors must be nearly parallel."""
        for _ in range(2):
            a, b = folded @ rng.standard_normal(folded.shape[1]), folded @ rng.standard_normal(folded.shape[1])
            if 1 - abs(a @ b) / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-300) <= max(100 * tol, 1e-9):
                return True
        return False
    for m1 in (d for d in range(1, m + 1) if m % d == 0):
        for n1 in (d for d in range(1, n + 1) if n % d == 0):
            m2, n2 = m // m1, n // n1
            if (m1, n1) in ((1, 1), (m, n)):
                continue
            cost = m1 * n2 * (n1 + m2)
            if cost >= w.size or (best and cost >= best.multiplications):
                continue
            folded = w.reshape(m1, m2, n1, n2).transpose(0, 2, 1, 3).reshape(m1 * n1, m2 * n2)
            if not nearly_rank_one(folded):
                continue
            u, s, vt = np.linalg.svd(folded, full_matrices=False)
            if np.sqrt((s[1:] ** 2).sum()) > max(tol, 1e-12) * np.sqrt((s ** 2).sum()):
                continue
            a, b = (u[:, 0] * np.sqrt(s[0])).reshape(m1, n1), (vt[0] * np.sqrt(s[0])).reshape(m2, n2)
            best = Representation("Kronecker", a.size + b.size, cost,
                                  lambda x, a=a, b=b: (a @ x.reshape(a.shape[1], b.shape[1]) @ b.T).reshape(-1),
                                  dict(left=a.shape, right=b.shape))
    return best


def circulant(w, tol=0.0):
    """W[i, j] = c[(i - j) mod n], applied with two fast Fourier transforms."""
    n = w.shape[0]
    if w.shape != (n, n) or n < 4:
        return None
    rows = np.arange(n)
    c = np.array([w[rows, (rows - k) % n].mean() for k in range(n)])
    if np.linalg.norm(w - c[(rows[:, None] - rows[None, :]) % n]) > max(tol, 1e-12) * np.linalg.norm(w):
        return None
    spectrum = np.fft.rfft(c)
    cost = int(2 * n * np.log2(n) + n)                 # an estimate: two transforms and one pointwise product
    return Representation("circulant", n, cost, lambda x: np.fft.irfft(spectrum * np.fft.rfft(x), n),
                          dict(estimate="multiplications are an operation-count estimate"))


def sparse(w, tol=0.0):
    """Keep the largest entries; drop as many of the smallest as the tolerance allows."""
    flat = np.sort(np.abs(w).ravel())
    dropped = int(np.searchsorted(np.sqrt(np.cumsum(flat ** 2)), max(tol, 1e-12) * np.linalg.norm(w), side="right"))
    kept = w.size - dropped
    if kept == 0 or kept >= w.size // 2:
        return None
    threshold = flat[dropped - 1] if dropped else -1.0
    matrix = csr_matrix(np.where(np.abs(w) > threshold, w, 0.0))
    return Representation("sparse", int(matrix.nnz), int(matrix.nnz), lambda x: matrix @ x)


FAMILIES = (low_rank, kronecker, circulant, sparse)


def measure(w, candidate, probes=16, seed=0):
    """Largest relative error of the representation on fresh random vectors."""
    rng = np.random.default_rng(seed)
    worst = 0.0
    for _ in range(probes):
        x = rng.standard_normal(w.shape[1])
        exact = w @ x
        worst = max(worst, float(np.linalg.norm(candidate.apply(x) - exact) / max(np.linalg.norm(exact), 1e-300)))
    return worst


def search(w, tol=0.0, seed=0):
    """Verified representations of W, cheapest first. The dense form is always among them."""
    w = np.asarray(w, float)
    allowed = max(4 * tol, 1e-9)
    found = []
    for candidate in [dense(w)] + [fit(w, tol) for fit in FAMILIES]:
        if candidate is None:
            continue
        error = measure(w, candidate, seed=seed)
        verdict = Verdict("measured" if error <= allowed else "refuted",
                          f"relative error on 16 random vectors, allowed {allowed:g}", error)
        if verdict.ok:
            found.append((candidate, verdict))
    return sorted(found, key=lambda pair: pair[0].multiplications)


def plan(w, tol=0.0, repeats=50, seed=0):
    """Choose a representation by stopwatch instead of by operation count.

    Every verified candidate is timed on this machine, on the same vectors and in turns. Returns
    rows with seconds per product, speed relative to dense, stored coefficients and measured
    error, fastest first. The first row is the plan. Fewer multiplications do not always mean
    less time, so the order can differ from that of `search`."""
    w = np.asarray(w, float)
    found = search(w, tol, seed)
    vectors = np.random.default_rng(seed).standard_normal((8, w.shape[1]))
    timings = {candidate.name: [] for candidate, _ in found}
    for round_ in range(repeats + 1):
        for candidate, _ in found:
            start = time.perf_counter()
            for x in vectors:
                candidate.apply(x)
            if round_:                                   # the first round warms up
                timings[candidate.name].append((time.perf_counter() - start) / len(vectors))
    seconds = {name: float(np.median(values)) for name, values in timings.items()}
    rows = [dict(form=candidate.name, seconds=seconds[candidate.name], speedup=seconds["dense"] / seconds[candidate.name],
                 multiplications=candidate.multiplications, parameters=candidate.parameters, error=verdict.error)
            for candidate, verdict in found]
    return sorted(rows, key=lambda row: row["seconds"])


def tensor_train(t, tol=0.0):
    """Cores of a tensor train within tol of T (Frobenius, relative), by successive SVDs."""
    t = np.asarray(t, float)
    dims = t.shape
    budget = max(tol, 1e-12) * np.linalg.norm(t) / np.sqrt(max(len(dims) - 1, 1))
    cores, rest, left = [], t, 1
    for size in dims[:-1]:
        u, s, vt = np.linalg.svd(rest.reshape(left * size, -1), full_matrices=False)
        tail = np.sqrt(np.concatenate([np.cumsum((s ** 2)[::-1])[::-1], [0.0]]))
        rank = max(1, int(np.argmax(tail <= budget)))
        cores.append(u[:, :rank].reshape(left, size, rank))
        rest, left = s[:rank, None] * vt[:rank], rank
    cores.append(rest.reshape(left, dims[-1], 1))
    return cores


def from_train(cores):
    out = cores[0]
    for core in cores[1:]:
        out = np.tensordot(out, core, axes=1)
    return out.reshape([c.shape[1] for c in cores])


def train_error(t, cores) -> Verdict:
    error = float(np.linalg.norm(from_train(cores) - t) / np.linalg.norm(t))
    return Verdict("measured", "relative Frobenius error of the reconstructed tensor", error)


def train_count(dims, ranks):
    """Coefficients of a tensor train with the given internal ranks (one fewer than dims)."""
    edges = [1, *ranks, 1]
    return sum(edges[i] * d * edges[i + 1] for i, d in enumerate(dims))


def low_rank_count(rows, columns, rank):
    return rank * (rows + columns)
