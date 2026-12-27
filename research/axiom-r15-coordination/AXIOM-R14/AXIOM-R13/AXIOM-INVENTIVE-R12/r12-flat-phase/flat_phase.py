"""Exact affine-flat phase identities and bounded parity cancellation.

For affine d-flat F in binary mask space, sum_{v in F} XOR(v·x) is
0, 2^(d-1), or 2^d. Hence 2^(4-d) times that sum vanishes mod8.
Discover useful flat dependencies; never infer equivalence from a score.
"""
import itertools,random,hashlib,json
from functools import lru_cache
from collections import defaultdict
from scientia_x.quantum_sparse_phase import (
    _Meter,_expand_parity,_canonical_parities,_route,_independent,
    verify_sparse_phase,SynthesisLimit)
from scientia_x.quantum_phase_synthesis import _monomials
from constants_phase import cost,evaluate,weighted
from phase_portfolio import compile_phase,verify_table,_key

def _add(p,m,c):
    if not m:return
    q=(p.get(m,0)+c)%8
    if q:p[m]=q
    else:p.pop(m,None)

def _xor(values):
    z=0
    for v in values:z^=v
    return z

def phase_from_gates(n,gates):
    """Recover parity factors from a linear-chart phase circuit.

    CZ/CCZ over current XOR coordinates are expanded by exact alternating
    subset parity identities. Nonlinear coordinate gates reject this
    representation, not the underlying unitary.
    """
    rows=[1<<i for i in range(n)];p={}
    for op,*v in gates:
        if op=='CX':
            a,b=v
            if max(a,b)>=n:return None
            rows[b]^=rows[a]
        elif op=='P8':
            j,c=v
            if j>=n:return None
            _add(p,rows[j],c)
        elif op in ('CZ','CCZ'):
            if max(v)>=n:return None
            w=[rows[j] for j in v];k=4//(1<<(len(w)-1))
            for d in range(1,len(w)+1):
                for sub in itertools.combinations(w,d):_add(p,_xor(sub),k if d%2 else -k)
        else:return None
    if rows!=[1<<i for i in range(n)]:return None
    return p

def _span_add(S,x):
    if x in S:return None
    return frozenset(S|{v^x for v in S})

@lru_cache(maxsize=5)
def all_flats(n):
    """Exhaustive affine 2-,3-,4-flats for n<=6, independent enumeration."""
    if not 1<=n<=6:raise ValueError('exhaustive width')
    N=1<<n;spaces={frozenset((0,))};out=[]
    for d in range(1,min(n,4)+1):
        nxt=set()
        for S in spaces:
            for x in range(1,N):
                T=_span_add(S,x)
                if T is not None:nxt.add(T)
        spaces=nxt
        if d<2:continue
        for S in spaces:
            unseen=set(range(N))
            while unseen:
                a=min(unseen);F=tuple(sorted(a^v for v in S));unseen.difference_update(F)
                out.append((d,F))
    return tuple(sorted(out))

def sampled_flats(n,p,cap,seed):
    """Support-neighbor affine flats, no enumeration of 2^n space."""
    r=random.Random(seed);support=tuple(sorted(p));pool=tuple(sorted(set(support)|{0}|{1<<j for j in range(n)}))
    if len(pool)<3:return ()
    out=set()
    # Deterministic local triples over support for 2-flat completions.
    if len(support)<=24:
        for a,b,c in itertools.combinations(support,3):
            F=tuple(sorted({a,b,c,a^b^c}))
            if len(F)==4:out.add((2,F))
            if len(out)>=cap//3:break
    for j in range(cap):
        d=(2,3,4)[j%3]
        if d>n:continue
        a=r.choice(support) if support else r.choice(pool)
        S=frozenset((0,))
        for _ in range(d):
            T=None
            for _ in range(8):
                x=r.choice(pool)^a
                T=_span_add(S,x)
                if T is not None:break
            if T is None:break
            S=T
        if len(S)!=(1<<d):continue
        out.add((d,tuple(sorted(a^v for v in S))))
        if len(out)>=cap:break
    return tuple(sorted(out))

def _weight(mask):return 2*mask.bit_count()-1 if mask else 0
def _proxy(p):return (sum(_weight(m) for m in p),sum(c&1 for c in p.values()),len(p))
def _proxy_key(v,objective):return v if objective=='native' else (v[1],v[0],v[2])

def flat_cancel(n,initial,*,steps=8,flat_budget=6000,objective='native',seed=72601):
    """Greedy exact phase-null relation search, preserve positive trajectory."""
    if not 1<=n<=128 or objective not in ('native','t') or not 0<=steps<=32 or not 1<=flat_budget<=50000:raise ValueError('bounds')
    p=dict(initial);trace=[];states=[dict(p)]
    for it in range(steps):
        if not p:break
        if n<=6:
            # Even for exhaustive generated universe, bound scoring. Rank
            # by current support overlap and weight overlap (not targets).
            candidates=all_flats(n)
            if len(candidates)>flat_budget:
                candidates=sorted(candidates,key=lambda f:(-sum(m in p for m in f[1]),-sum(_weight(m) for m in f[1] if m in p),f))[:flat_budget]
        else:candidates=sampled_flats(n,p,flat_budget,seed+it)
        before=_proxy(p);best=None
        for d,F in candidates:
            vals=[(m,p.get(m,0),_weight(m)) for m in F if m]
            if not any(c for m,c,w in vals):continue
            base=1<<(4-d)
            for k in range(base,8,base):
                dg=dt=dc=0
                for m,c,w in vals:
                    after=(c+k)%8
                    dg+=w*(bool(after)-bool(c));dt+=(after&1)-(c&1);dc+=bool(after)-bool(c)
                v=(before[0]+dg,before[1]+dt,before[2]+dc)
                if _proxy_key(v,objective)>=_proxy_key(before,objective):continue
                key=(_proxy_key(v,objective),d,F,k)
                if best is None or key<best[0]:best=(key,d,F,k,v)
        if best is None:break
        _,d,F,k,v=best
        for m in F:_add(p,m,k)
        assert _proxy(p)==v
        trace.append({'dimension':d,'flat':F,'coefficient':k,'before':before,'after':v})
        states.append(dict(p))
    return p,trace,states

def _poly(n,p,term_budget=500000):
    meter=_Meter(term_budget,50000000);out={}
    for m,c in p.items():_expand_parity(out,m,c,meter)
    return out

def _cert(n,poly,gates,phase,table):
    if table is not None:return verify_table(n,table,gates,phase)
    return verify_sparse_phase(n,poly.items(),gates,global_phase=phase,circuit_global_phase=phase)

def optimize(n,*,table=None,monomials=None,global_phase=0,incumbent=None,steps=8,flat_budget=6000,objective='native'):
    """Compile exact candidate from canonical or supplied incumbent phase route.

    Small arbitrary outside weighted hierarchy retains incumbent, as no
    linear parity polynomial representation is assumed for those phases.
    Large sparse input is symbolic, never a truth table.
    """
    if (table is None)==(monomials is None):raise ValueError('one source')
    if table is not None:
        table=tuple(table)
        if not 1<=n<=8 or len(table)!=1<<n or any(type(c)!=int or not 0<=c<8 for c in table):raise ValueError('table')
        p=_monomials(n,table);global_phase=p.pop(0,0)
    else:
        if type(n)!=int or not 1<=n<=128 or type(global_phase)!=int or not 0<=global_phase<8:raise ValueError('symbolic bounds')
        p={}
        for j,(m,c) in enumerate(monomials):
            if j>=500000 or type(m)!=int or not 0<m<1<<n or type(c)!=int or not 0<=c<8:raise ValueError('symbolic term')
            _add(p,m,c)
    if incumbent is None:
        kw={'table':table} if table is not None else {'monomials':p.items(),'global_phase':global_phase}
        incumbent=compile_phase(n,**kw,objective=objective)
    ig=tuple(tuple(g) for g in incumbent['gates']);off=incumbent['global_phase']
    if table is None and off!=global_phase:raise ArithmeticError('incumbent global phase mismatch')
    ic=cost(n,ig);icert=_cert(n,p,ig,off,table)
    best={'method':'R11_incumbent','gates':ig,'global_phase':off,'cost':ic,'certificate':icert}
    if not weighted(p):return {**best,'status':'outside_weighted_parity_hierarchy','candidate_costs':{},'traces':[]}
    seeds=[('canonical',_canonical_parities(p,_Meter(500000,50000000)))]
    q=phase_from_gates(n,ig)
    if q is not None and off==global_phase and q!=seeds[0][1]:
        assert _poly(n,q)==p
        seeds.append(('incumbent_parity',q))
    seen=set();costs={};traces=[];verified=0;rejected=[]
    for name,q in seeds:
        assert _poly(n,q)==p
        # Both cost objectives are hypotheses; real emitted resource
        # metric is the deployment authority.
        for mode in ('native','t'):
            final,trace,states=flat_cancel(n,q,steps=steps,flat_budget=flat_budget,objective=mode)
            traces.append({'seed':name,'mode':mode,'initial_proxy':_proxy(q),'final_proxy':_proxy(final),'steps':trace})
            for j,state in enumerate(states):
                key=tuple(sorted(state.items()))
                if key in seen:continue
                seen.add(key)
                assert _poly(n,state)==p
                try:
                    candidates=[('independent',_independent(state,2000000)),('shared',_route(n,state.items(),2000000,2000000)[0])]
                except SynthesisLimit as e:rejected.append((name,str(e)));continue
                for route,g in candidates:
                    c=cost(n,g);tag=f'{name}:{mode}:{j}:{route}'
                    cert=_cert(n,p,g,global_phase,table);verified+=1;costs[tag]=c
                    if _key(c,objective)<_key(best['cost'],objective):
                        best={'method':tag,'gates':g,'global_phase':global_phase,'cost':c,'certificate':cert}
    return {**best,'status':'weighted_checked','incumbent_cost':ic,'candidate_costs':costs,'traces':traces,
            'verified_new_candidates':verified,'rejections':rejected}
