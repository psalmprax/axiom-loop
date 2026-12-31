"""Cross-check local descent, level-one realizations and tensor categories."""

import json
from itertools import product

from character_transfer import restrict
from kisin_modules import Kisin, u
from modular_realization import (
    dimension,
    geometric_factor,
    geometric_trace,
    realization,
)
from prism_descent import descend, transition
from satake_diagrams import basis, compare_hom


def audit():
    covers = 0
    for p, d in ((2, 2), (3, 2), (3, 3), (5, 3)):
        for E in (u - p, u**2 + p * u + p):
            base = Kisin(p, [[0, E], [1, 0]], E)
            frame = [[1, u + u ** (d + 1)], [0, 1]]
            local = base.pullback(d).gauge(frame)
            witness = descend(local, d, transition(frame), 1)
            if witness.base != base:
                raise ArithmeticError("descent mismatch")
            covers += 1
    traces = factors = 0
    for k in range(12, 37, 2):
        if not dimension(k):
            continue
        for p in (5, 7, 11, 13, 17, 19, 23, 29, 31):
            F = realization(k, p)
            for m in range(1, 4):
                if p**m <= 257:
                    if (F**m).trace() != geometric_trace(k, p, m):
                        raise ArithmeticError(f"trace mismatch at {(k, p, m)}")
                    traces += 1
            if p ** dimension(k) <= 257:
                if tuple(F.charpoly().all_coeffs()) != geometric_factor(k, p):
                    raise ArithmeticError(f"factor mismatch at {(k, p)}")
                factors += 1
    compositions = 0
    for m, r, n in product(range(4), repeat=3):
        for f, g in product(basis(m, r), basis(r, n)):
            scalar, h = f.then(g)
            if scalar * h.matrix() != g.matrix() * f.matrix():
                raise ArithmeticError("diagram composition mismatch")
            compositions += 1
    source = ((2, -1), (-3, 2))
    target = ((2, -1), (-1, 2))
    branch = restrict(source, (0, 1), target, ((0, 1), (1, 1)))
    if branch != {(1, 1): 1, (1, 0): 1, (0, 1): 1}:
        raise ArithmeticError("G2 restriction mismatch")
    return {
        "covers": covers,
        "frobenius_traces": traces,
        "local_polynomials": factors,
        "diagram_compositions": compositions,
        "endomorphism_ranks": [compare_hom(n, n) for n in range(5)],
        "G2_adjoint_A2_weights": sorted(branch.items()),
    }


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True))
