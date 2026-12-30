"""Re-emit the independently verified public A14 consuming20 native circuit.

Source plan: public thembones DQI generator exp/frontier/a14, retrieved
from the pinned Matt Liston generator kit; the adapter was independently
constructed and its polynomial phase transcript converted to the original
nested_norm_inverse tower convention. This is a transferred public result,
not an original 20-Toffoli discovery.
"""
from pathlib import Path
import kickmix as km
import hashlib
HERE=Path(__file__).resolve().parents[2]/'docs/evidence/axiom-geo-r10/public20'
TEXT=(HERE/'imported-gf64.kmx').read_text()
def emit(builder,source,text=TEXT):
    assert len(source)==6
    scratch=builder.alloc_qubits(6);w=list(source)+list(scratch)
    bits=builder.alloc_bits(12)
    for line in text.splitlines():
        p=line.split();op=p[0]
        if op in('APPEND_TO_REGISTER','REGISTER'):continue
        def q(i):return w[int(p[i][1:])]
        def bit(i):return bits[int(p[i][1:])]
        if op=='CX':builder.cx(q(1),q(2))
        elif op=='SWAP':builder.swap(q(1),q(2))
        elif op=='X':builder.x(q(1))
        elif op=='CCX':builder.ccx(q(1),q(2),q(3))
        elif op=='HMR':builder.hmr(q(1),bit(2))
        elif op=='Z':
            assert p[2]=='if';builder.cz(q(1),bit(3))
        elif op=='CZ':
            assert p[3]=='if';builder.ccz(q(1),q(2),bit(4))
        elif op=='BIT_STORE0':builder.bit_store(bit(1),False)
        elif op=='BIT_INVERT':
            assert p[2]=='if';builder.cx(bit(3),bit(1))
        else:raise ValueError(op)
    builder.free(scratch);builder.free(bits[:6])
    return bits[6:9],bits[9:12]
def inverse_six_deferred(builder,source):return emit(builder,source)
def inverse_six_deferred_affine(builder,source):
    return emit(builder,source,(HERE/'affine-gf64.kmx').read_text())
def inverse_six_deferred_refit(builder,source):
    return emit(builder,source,(HERE/'refit-affine-gf64.kmx').read_text())
