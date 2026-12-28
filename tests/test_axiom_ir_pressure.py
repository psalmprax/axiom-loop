from itertools import product
from random import Random

import pytest

from axiom_loop.ir.pressure import minimum_disturbance, verify_pressure


def test_pressure_matches_subsets_with_borrowed_capacity():
    rng = Random(8601)
    for _ in range(120):

        def samples(n, rng=rng):
            return [tuple(sorted(rng.sample(range(10), 2))) for _ in range(n)]

        intervals = samples(rng.randrange(9))
        extra = samples(rng.randrange(4))
        cap = rng.randrange(4)
        limit = [cap + sum(a <= t < b for a, b in extra) for t in range(10)]
        optimum = min(
            len(intervals) - sum(keep)
            for keep in product((0, 1), repeat=len(intervals))
            if all(
                sum(k for (a, b), k in zip(intervals, keep, strict=True) if a <= t < b)
                <= limit[t]
                for t in range(10)
            )
        )
        witness, result = minimum_disturbance(intervals, extra, cap)
        assert result["minimum_disturbed"] == optimum
        assert verify_pressure(intervals, extra, cap, witness) == result


def test_pressure_rejects_bad_witnesses_and_duplicate_charges():
    intervals = [(0, 8), (1, 4), (4, 8)]
    witness, result = minimum_disturbance(intervals, [], 1)
    assert result["minimum_disturbed"] == 1
    for bad in (
        {"points": []},
        {"points": [1, 1]},
        {"disturbed": []},
        {"disturbed": [True]},
        {"disturbed": [1, 2]},
        {"disturbed": [0, 0]},
    ):
        with pytest.raises(ValueError):
            verify_pressure(intervals, [], 1, witness | bad)
    with pytest.raises(ValueError):
        minimum_disturbance([(1, 1)], [], 0)
