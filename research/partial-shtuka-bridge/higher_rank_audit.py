"""Cross-check the nonabelian examples, transfers, convolution and local modules."""

import json
from itertools import combinations_with_replacement

from artin_gl2 import CUBICS, artin_local, artin_projectors, match_forms
from functorial_transfer import transfer, unramified_polynomial
from kisin_modules import Kisin, u
from quadratic_correspondence import Quadratic
from satake_fibres import compare_satake


def audit(limit=512):
    training = 16
    if limit <= max(CUBICS):
        raise ValueError("holdout must reach every ramified prime")
    checks = 0
    for d, cubic in CUBICS.items():
        matches = match_forms(cubic, CUBICS, training, limit)
        if matches != {d: ()}:
            raise ArithmeticError(f"unresolved theta match at {d}: {matches}")
        for p in (2, 3, 5, 7, 11, 13, 17, 19, d):
            local = artin_local(cubic, p)
            exterior = transfer(local, 2, "exterior").polynomial()
            if exterior != Quadratic(d).automorphic_factor(p):
                raise ArithmeticError(f"determinant mismatch at {d},{p}")
            symmetric = transfer(local, 2).polynomial()
            factor = local.polynomial()
            # Sym^2 of the standard S3 representation is 1 + standard.
            if symmetric != tuple(a - b for a, b in zip((*factor, 0), (0, *factor))):
                raise ArithmeticError(f"symmetric square mismatch at {d},{p}")
            if p != d and unramified_polynomial(factor, 2) != symmetric:
                raise ArithmeticError(f"unramified transfer mismatch at {d},{p}")
            checks += 1
    examples = endpoints = 0
    for rank in range(2, 6):
        for steps in combinations_with_replacement(range(1, rank), 3):
            endpoints += len(compare_satake(rank, steps))
            examples += 1
    module = Kisin(3, [[0, u - 3], [1, 0]])
    changed = module.gauge([[1, u], [0, 1]])
    a, b = module.certify(1), changed.certify(1)
    if a.elementary != b.elementary or a.slopes != b.slopes:
        raise ArithmeticError("inconsistent Frobenius basis change")
    return {
        "levels": sorted(CUBICS),
        "training_per_level": training,
        "held_out_coefficients": len(CUBICS) * (limit - training),
        "transfer_places": checks,
        "tensor_cube_ranks": {k: v.rank() for k, v in artin_projectors(3).items()},
        "convolutions": examples,
        "nonempty_endpoints": endpoints,
        "elementary_divisors": a.elementary,
        "newton_slopes": list(map(str, a.slopes)),
    }


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True))
