"""Bounded independent monomial-circuit adjudication; no official promotion.

Every legal affine input is checked, including the output value, phase and
zero restoration of unmapped coordinates. Classical/measurement gates and
larger domains are explicitly outside this verifier's scope.
"""
from .resource_portfolio import _counts,_cost,TOFFOLI_LIKE

MONOMIAL={'NEG','Z','CZ','CCZ','X','CX','CCX','SWAP','CSWAP'}
MAX_WIDTH=12

def _checked(gates,width):
    frozen=tuple((op,tuple(q),b,c) for op,q,b,c in gates)
    _counts(frozen,width)
    if any(op not in MONOMIAL or b is not None or c is not None for op,q,b,c in frozen):
        raise ValueError('measurement, classical control or nonmonomial gate unsupported')
    return frozen

def _layout(layout,width,n):
    layout=tuple(layout)
    used=[q for q in layout if q is not None]
    if len(layout)!=width or len(set(used))!=len(used) or any(type(q) is not int or not 0<=q<n for q in used):
        raise ValueError('invalid physical layout')
    return layout

def _simulate(gates,state):
    phase=0
    for op,q,_,_ in gates:
        if op in ('NEG','Z','CZ','CCZ'):
            phase ^= int(all(state>>i&1 for i in q))
        elif op in ('X','CX','CCX'):
            if all(state>>i&1 for i in q[:-1]):state ^= 1<<q[-1]
        else:
            if op=='CSWAP' and not state>>q[0]&1:continue
            a,b=q[-2:]
            if ((state>>a)^(state>>b))&1:state ^= (1<<a)|(1<<b)
    return state,phase

def _pack(state,layout): return sum((state>>q&1)<<i for i,q in enumerate(layout) if q is not None)
def _unpack(state,layout): return sum((state>>i&1)<<q for i,q in enumerate(layout) if q is not None)

def verify_local_candidate(n,rows,source,candidate):
    if type(n) is not int or not 1<=n<=MAX_WIDTH: raise ValueError('bounded verification width exceeded')
    rows=tuple(rows)
    if any(type(r) is not int or r<=0 or r>>(n+1) for r in rows):raise ValueError('invalid affine constraint')
    w=candidate['width']
    if type(w) is not int or not 1<=w<=n:raise ValueError('invalid core width')
    source=_checked(source,n);en=_checked(candidate['encode'],n);co=_checked(candidate['operations'],w);de=_checked(candidate['decode'],n)
    a=_layout(candidate['input_physical_to_original'],w,n);b=_layout(candidate['output_physical_to_original'],w,n)
    checked=0
    for x in range(1<<n):
        if any((r&(x|(1<<n))).bit_count()&1 for r in rows):continue
        checked+=1
        expected,phase=_simulate(source,x);u,p=_simulate(en,x);v=_pack(u,a)
        if _unpack(v,a)!=u:raise ValueError(f'input scratch not restored: {x}')
        z,q=_simulate(co,v);out=_unpack(z,b)
        if _pack(out,b)!=z:raise ValueError(f'output scratch not restored: {x}')
        actual,r=_simulate(de,out)
        if (actual,p^q^r)!=(expected,phase):raise ValueError(f'value or phase counterexample: {x}')
    if not checked:raise ValueError('empty affine input domain')
    return {'verified':True,'basis_assignments':checked,'proof_scope':'exhaustive legal monomial basis and phase'}

def _canonical(g):
    op,q,b,c=g
    if op in ('CZ','CCZ','SWAP'):q=tuple(sorted(q))
    elif op in ('CCX',):q=tuple(sorted(q[:-1]))+q[-1:]
    elif op=='CSWAP':q=q[:1]+tuple(sorted(q[1:]))
    return op,q,b,c

def _rw(g):
    op,q,_,_=g
    read=set(q)
    write=set() if op in ('NEG','Z','CZ','CCZ') else set(q[-2:] if op in ('SWAP','CSWAP') else q[-1:])
    return read,write

def cancel_commuting_involutions(gates,width):
    """Cancel equal self-inverse gates across only proven commuting gates."""
    out=[]
    for gate in map(_canonical,_checked(gates,width)):
        r,w=_rw(gate)
        for i in range(len(out)-1,max(-1,len(out)-65),-1):
            prev=out[i]
            if prev==gate:
                del out[i];break
            rr,ww=_rw(prev)
            if w&rr or ww&r:out.append(gate);break
        else:out.append(gate)
    return tuple(out)

def _native(n,rows,source):
    return dict(width=n,encode=(),operations=cancel_commuting_involutions(source,n),decode=(),input_physical_to_original=tuple(range(n)),output_physical_to_original=tuple(range(n)))

def evaluate_verified_portfolio(n, rows, source, routes):
    """Admit only independently replayed candidates and noninferior static costs."""
    if type(n) is not int or not 1<=n<=MAX_WIDTH:raise ValueError('bounded verification width exceeded')
    rows=tuple(rows);source=_checked(source,n);base=_cost(_counts(source,n))
    results=[];rejected=[]
    def admit(name,candidate):
        try:
            result=verify_local_candidate(n,rows,source,candidate)
            w=candidate['width']
            total=_cost(_counts(candidate['encode'],n)+_counts(candidate['operations'],w)+_counts(candidate['decode'],n))
            results.append(dict(route=name,local_width=w,total=total,basis_assignments=result['basis_assignments']))
        except (ValueError,TypeError,KeyError,IndexError,AssertionError) as e:
            rejected.append(dict(route=name,reason=str(e)))
    admit('commuting_cancel',_native(n,rows,source))
    for name,(compiler,checker) in sorted(routes.items()):
        try:
            c=compiler(n,rows,source)
            if checker(n,rows,source,c).get('verified') is not True:raise ValueError('certificate rejected')
            admit(name,c)
            optimized=dict(c)
            for k,width in (('encode',n),('operations',c['width']),('decode',n)):
                optimized[k]=cancel_commuting_involutions(c[k],width)
            if any(tuple(c[k])!=optimized[k] for k in ('encode','operations','decode')):admit(name+'+cancel',optimized)
        except (ValueError,TypeError,KeyError,IndexError,AssertionError) as e:
            rejected.append(dict(route=name,reason=str(e)))
    eligible=[r for r in results if r['total']['operations']<=base['operations'] and r['total']['toffoli_like']<=base['toffoli_like'] and (r['local_width']<n or r['total']['operations']<base['operations'] or r['total']['toffoli_like']<base['toffoli_like'])]
    # Interface width has not changed; count Toffoli-like gates before local width.
    best=min(eligible,key=lambda r:(r['total']['toffoli_like'],r['total']['operations'],r['local_width'],r['route']),default=None)
    return dict(source=base,selected=best['route'] if best else 'source',selected_cost=best['total'] if best else base,selected_local_width=best['local_width'] if best else n,candidates=results,rejected=rejected,interface_width=n,full_circuit_verified=False,competition_promotion=False)
