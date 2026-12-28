from itertools import product
from random import Random
import pytest
from axiom_loop.ir.weighted_pressure import minimum_weighted_disturbance, verify_weighted_pressure


def test_exact_weighted_optima_against_subsets():
    rng=Random(929181)
    for _ in range(240):
        intervals=[tuple(sorted(rng.sample(range(11),2))) for _ in range(rng.randrange(11))]
        weights=[rng.randrange(1,20) for _ in intervals];cap=rng.randrange(5)
        optimum=min(sum(w for w,x in zip(weights,keep) if not x)
                    for keep in product((False,True),repeat=len(intervals))
                    if all(sum(x for (a,b),x in zip(intervals,keep) if a<=t<b)<=cap for t in range(11)))
        witness, result=minimum_weighted_disturbance(intervals,weights,cap)
        assert result["minimum_weight_disturbed"]==optimum
        assert verify_weighted_pressure(intervals,weights,cap,witness)==result


def test_lexicographic_and_tamper_checks():
    # Longest interval greedy may discard HMR; exact weighted selection can
    # instead retain it when cardinality is unchanged.
    intervals=[(0,6),(0,5),(5,6)]
    witness,result=minimum_weighted_disturbance(intervals,[5,4,4],1)
    assert witness["disturbed"]==[0] and result["minimum_weight_disturbed"]==5
    intervals=[(0,6),(0,6)]
    witness,result=minimum_weighted_disturbance(intervals,[4,3],1)
    assert witness["disturbed"]==[1]
    for change in ({"disturbed":[0]}, {"disturbed":[]}, {"disturbed":[True]},
                   {"potentials":[0]*len(witness["potentials"])}, {"potentials":[1.0,2]}):
        with pytest.raises(ValueError):verify_weighted_pressure(intervals,[4,3],1,witness|change)
    assert minimum_weighted_disturbance([],[],0)[1]["minimum_weight_disturbed"]==0
