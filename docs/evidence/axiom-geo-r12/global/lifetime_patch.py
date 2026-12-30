"""One spare bit cache for repeated norm construction and hoist product.
Patch copied public confluent_ext.py only. Requires R11 0-point retained T.
"""
from pathlib import Path
import sys
HELPERS='''
def _r12_term_cache(builder,left,right,cache,target,create):
    from tower_inverse import kernel
    from field_tensor import parity_pivot,accumulate_product
    terms=kernel(len(target));a,b,w=terms[0]
    if create:
        x=parity_pivot(builder,left,a);y=parity_pivot(builder,right,b)
        builder.ccx(x,y,cache[0])
        parity_pivot(builder,right,b);parity_pivot(builder,left,a)
    accumulate_product(builder,left,right,target,terms[1:])
    for i in range(len(target)):
        if w>>i&1:builder.cx(cache[0],target[i])


def _r12_term_release(builder,left,right,cache):
    from tower_inverse import kernel
    from field_tensor import parity_pivot
    a,b,_=kernel(len(left))[0]
    m=builder.alloc_bits(1);builder.hmr(cache,m)
    x=parity_pivot(builder,left,a);y=parity_pivot(builder,right,b)
    builder.ccz(m[0],x,y)
    parity_pivot(builder,right,b);parity_pivot(builder,left,a)
    builder.free(m);builder.free(cache)


def _r12_cached_norm(builder,left,right,delta,cache,create):
    from tower_inverse import norm_columns
    from quantum_reciprocal import xor_linear
    target=builder.alloc_qubits(len(left))
    _r12_term_cache(builder,left,right,cache,target,create)
    a,b=norm_columns(len(left),delta)
    xor_linear(builder,left,target,a);xor_linear(builder,right,target,b)
    return target

'''
def patch(src,hoist=True,norm=True):
    def replace(a,b):
        nonlocal src
        assert src.count(a)==1,a;src=src.replace(a,b)
    replace('def divide_two(Original, builder, source, t1, t2, delta=2048):',HELPERS+'def divide_two(Original, builder, source, t1, t2, delta=2048):')
    if hoist:
        a=src.index('    def hoist_block4(');end=src.index('\n    def carry_term(',a)
        body=src[a:end]
        assert 'viewB(0, True); make_T(0); shareB(0); inplace0(True); viewB(0, False)' in body,'Need R11 hoist'
        def breplace(a,b):
            nonlocal body
            assert body.count(a)==1,a;body=body.replace(a,b)
        breplace('        def make_Tinf():','        def make_Tinf(create):')
        breplace('            self.sqrt12(b1w); self.xp(b, b1w, a1w, T); self.sq12(b1w); s1_into(T, 1)',
                 '            self.sqrt12(b1w)\n            if cache is None:self.xp(b,b1w,a1w,T)\n            else:_r12_term_cache(b,b1w,a1w,cache,T,create)\n            self.sq12(b1w); s1_into(T, 1)')
        breplace('        Wk = b.alloc_qubits(24); V3, T = Wk[:12], Wk[12:]',
                 '        Wk = b.alloc_qubits(24); V3, T = Wk[:12], Wk[12:]\n        cache=b.alloc_qubits(1) if b.num_allocated_qubits<889 else None')
        breplace('        make_Tinf(); lin_Vinf(V3); self.xp(b, T, p1w, V3); drop_Tinf()',
                 '        make_Tinf(True); lin_Vinf(V3); self.xp(b, T, p1w, V3); drop_Tinf()')
        breplace('        make_Tinf(); lin_Vinf(V3); self.erase_product(b, T, p1w, V3); drop_Tinf()',
                 '        make_Tinf(False); lin_Vinf(V3); self.erase_product(b, T, p1w, V3); drop_Tinf()\n        if cache is not None:\n            self.sqrt12(b1w); _r12_term_release(b,b1w,a1w,cache); self.sq12(b1w)')
        src=src[:a]+body+src[end:]
    if norm:
        a=src.index('def restore_multi(');end=src.index('\n\ndef quotient_phase_multi(',a)
        body=src[a:end]
        def breplace(a,b):
            nonlocal body
            assert body.count(a)==1,a;body=body.replace(a,b)
        breplace('    inverse_norm = Original._inverse_norm(builder, source, delta)',
                 '''    # The published _inverse_norm has 24 additional live wires.
    # Preserve all source hook calls and refuse cache when at cap.
    cache=builder.alloc_qubits(1) if builder.num_allocated_qubits+25<=889 else None
    if cache is None:
        inverse_norm = Original._inverse_norm(builder, source, delta)
    else:
        saved=Original.init_norm
        calls=[0]
        def init_cached(b,l,r,d):
            calls[0]+=1
            assert b is builder and tuple(l)==tuple(source[:12]) and tuple(r)==tuple(source[12:]) and d==delta
            return _r12_cached_norm(b,l,r,d,cache,True)
        Original.init_norm=init_cached
        try:inverse_norm=Original._inverse_norm(builder,source,delta)
        finally:Original.init_norm=saved
        assert calls==[1]
'''.rstrip())
        breplace('    norm = init_norm(builder, source[:12], source[12:], delta)',
                 '    norm = init_norm(builder, source[:12], source[12:], delta) if cache is None else _r12_cached_norm(builder,source[:12],source[12:],delta,cache,False)')
        breplace('    builder.free(norm)', '    builder.free(norm)\n    if cache is not None:_r12_term_release(builder,source[:12],source[12:],cache)')
        src=src[:a]+body+src[end:]
    compile(src,'confluent_r12_patch','exec')
    return src
if __name__=='__main__':
    p=Path(sys.argv[1]);p.write_text(patch(p.read_text()))
