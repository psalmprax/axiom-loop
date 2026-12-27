"""Bounded gauge phase and source interval regression tests."""
from itertools import product
import pytest
from axiom_loop.ir.ff import Field
from axiom_loop.ir.projective_phase import emit,emit_factored,emit_echo_factored,oracle,guarded_echo,compressed_mask_rows,matrix_to_cx


def evaluate(gates,state):
    p=0
    for op,qs,_,_ in gates:
        if op&1:
            if all(state>>q&1 for q in qs[:-1]):state^=1<<qs[-1]
        else:p^=int(all(state>>q&1 for q in qs))
    return state,p


def test_exact_phase_and_arbitrary_input_restoration():
    f=Field(2,7)
    for mask,degree in product(range(4),range(3)):
        for method in (emit,emit_factored,emit_echo_factored):
            gates=method(f,mask,degree)
            for i in range(256):assert evaluate(gates,i)==(i,oracle(f,mask,degree,i))


def test_invalid_scale_discard_is_not_phase_preserving():
    f=Field(2,7);i=66
    assert oracle(f,1,1,i)!=oracle(f,1,0,i)
    gates=emit_echo_factored(f,1,1)
    assert any(evaluate(gates[:-1],x)!=(x,oracle(f,1,1,x)) for x in range(256))


def test_dirty_guard_target_never_overlaps_support():
    with pytest.raises(ValueError):guarded_echo(8,[0,1],[(4,5)],0)
    with pytest.raises(ValueError):guarded_echo(8,[0,1],[(4,5)],4)
    gates=guarded_echo(8,[0,1],[(4,5),(6,7)],2)
    for x in range(256):
        expected=int(all(x>>q&1 for q in (0,1))) & (int(all(x>>q&1 for q in (4,5)))^int(all(x>>q&1 for q in (6,7))))
        assert evaluate(gates,x)==(x,expected)


def test_mask_map_invertible_and_correct():
    for f in (Field(2,7),Field(3,11)):
        for degree in (1,2):
            for mask in range(1,1<<f.degree):
                rows=compressed_mask_rows(f,mask,degree);g=matrix_to_cx(rows,0)
                for x in range(1<<f.degree):
                    y=sum(((r&x).bit_count()&1)<<i for i,r in enumerate(rows))
                    assert evaluate(g,x)==(y,0)
                    assert evaluate(g[::-1],y)==(x,0)
    with pytest.raises(ValueError):matrix_to_cx([1,1],0)


def test_source_coordinate_overlap_profile_not_wire_sum():
    from axiom_loop.ir.window import overlap_profile
    r=overlap_profile([(1,3,7),(2,5,8),(3,10,12)],4,11)
    assert r['distinct_peak_coordinates_relieved']==5
    assert r['wire_event_coordinates_relieved']==7
    assert r['max_simultaneous_virtual']==2
    assert r['longest_contiguous_relief']==4
    assert r['pointwise_min_local_scratch']==47
    with pytest.raises(ValueError):overlap_profile([(1,3,7),(1,5,8)],4,11)
