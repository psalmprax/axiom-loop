"""Reproducible discovery, holdout and counterexample checks. Run with Python."""

import json

from finite_hecke_general import hecke
from hecke_spectrum import discover_relation, relation_residual, spectrum
from quadratic_correspondence import Quadratic, discover_conductors, residual_sign
from sympy import Matrix, eye, interpolate, symbols


def _borel(q):
    _, B, cosets, table = hecke(2, q)
    e = cosets.index(set(B))
    s = 1 - e
    return Matrix([table[e, s], table[s, s]]).T.extract([e, s], [0, 1])


def audit():
    # Learn from exhaustive convolution only. Test a new field and a new rank.
    observations = {p: discover_relation([_borel(p)]) for p in (2, 3)}
    q = symbols("q")
    formula = tuple(
        interpolate([(p, c[i]) for p, c in observations.items()], q) for i in range(2)
    )
    for p, A in ((5, _borel(5)), (8, spectrum((0, 1), 8)[0])):
        coefficients = tuple(x.subs(q, p) for x in formula)
        if not relation_residual(A, coefficients).is_zero_matrix:
            raise ArithmeticError("quadratic failed on held-out operator")
        if relation_residual(A + eye(A.rows), coefficients).is_zero_matrix:
            raise ArithmeticError("shifted operator escaped falsification")

    source = Quadratic(23)
    samples = {p: source.artin(p).polynomial() for p in (2, 3, 5, 7, 11, 13, 17, 19)}
    candidates = discover_conductors(samples, 50)
    if len(candidates) != 1:
        raise ArithmeticError("ambiguous conductor")
    target = Quadratic(candidates[0])
    heldout = (23, 29, 31, 37, 41, 43, 47)
    checks = 0
    for p in heldout:
        predicted = target.automorphic_factor(p)
        actual = source.artin(p)
        if actual.polynomial() != predicted:
            raise ArithmeticError(f"factor mismatch at {p}")
        for ell in (3, 5, 7):
            if residual_sign(actual, ell) != tuple(n % ell for n in predicted):
                raise ArithmeticError(f"residual mismatch at {p} modulo {ell}")
            checks += 1
    if not source.discrepancies({29: (1, 0)}):
        raise ArithmeticError("corrupted factor escaped falsification")
    return {
        "monic_quadratic_low_coefficients": list(map(str, formula)),
        "held_out_operators": 2,
        "conductor_candidates": list(candidates),
        "held_out_places": list(heldout),
        "residual_checks": checks,
        "rejected_mutations": 3,
    }


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True))
