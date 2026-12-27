"""Proof-producing hybrid phase compiler, bounded multi-resource portfolio."""
import itertools,math,hashlib,json
from collections import Counter
from scientia_x.quantum_phase_synthesis import (
    synthesize_phase_table,_monomials,SynthesisLimit)
from scientia_x.quantum_sparse_phase import (
    synthesize_sparse_phase,verify_sparse_phase,_Meter,_expand_parity,
    _direct,_independent,_route,_canonical_parities)
from constants_phase import (
    maps as constant_maps,permutation_circuit,evaluate,cost,emit_arbitrary,
    linear_map_circuit)
from semantic_baselines import marked_phase,controlled_phase
from prime_phase import prime_basis,linear_perm,maps as prime_maps,weighted,transp_count

METRICS=('native_gates','depth','T_proxy','entangler_proxy','ancilla')
def _digest(obj):return hashlib.sha256(json.dumps(obj,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def _key(c,objective):
    if objective=='native':return tuple(c[k] for k in METRICS)
    if objective=='t':return (c['T_proxy'],c['entangler_proxy'],c['native_gates'],c['depth'],c['ancilla'])
    if objective=='depth':return (c['depth'],c['native_gates'],c['T_proxy'],c['entangler_proxy'],c['ancilla'])
    if objective=='entangler':return (c['entangler_proxy'],c['T_proxy'],c['native_gates'],c['depth'],c['ancilla'])
    if objective=='balanced':
        # Explicit transparent proxy, not calibrated physical execution cost.
        return (c['native_gates']+c['depth']+2*c['T_proxy']+c['entangler_proxy']+4*c['ancilla'],*tuple(c[k] for k in METRICS))
    raise ValueError('unsupported objective')

def dominates(a,b):
    return all(a[k]<=b[k] for k in METRICS) and any(a[k]<b[k] for k in METRICS)

def verify_table(n,table,gates,phase):
    for x,want in enumerate(table):
        if evaluate(gates,x,phase)!=(x,want):raise ArithmeticError('exact phase/ancilla certificate mismatch')
    return {'verified':True,'basis_checks':1<<n,'source_sha256':_digest((n,table)), 'gate_sha256':_digest(gates),
            'global_phase':phase,'clean_ancilla_restore':True}

def _cand(n,g,phase,method):
    return {'gates':tuple(g),'global_phase':phase,'method':method,'cost':cost(n,g)}

def _cube_gate(n,mask,value,c):
    if not mask:return (),c
    pos=tuple(i for i in range(n) if value>>i&1)
    neg=tuple(i for i in range(n) if mask>>i&1 and not value>>i&1)
    # Positive one-/two-/three-bit subsets can use native phase gates;
    # general signed cubes use exact reversible conjunction.
    if not neg and mask.bit_count()==1:return (('P8',pos[0],c),),0
    if not neg and c==4 and len(pos) in (2,3):return (('CZ' if len(pos)==2 else 'CCZ',*pos),),0
    return controlled_phase(n,pos,neg,c),0

def disjoint_cube_cover(n,table,offset=None):
    """Discover homogeneous Boolean subcubes by exact finite merging.

    Enumerate valid cubes from nonzero singleton residuals, merge adjacent
    same-coefficient equal-mask cubes, then choose a disjoint cover
    greedily by coverage and emitted cost. Exact verification follows.
    """
    if offset is None:offset=Counter(table).most_common(1)[0][0]
    full=(1<<n)-1;cur={(full,x,(v-offset)%8) for x,v in enumerate(table) if v!=offset};all_cubes=set(cur)
    while cur:
        nxt=set()
        for mask,x,c in cur:
            v=mask
            while v:
                b=v&-v;v^=b
                if x&b==0 and (mask,x|b,c) in cur:nxt.add((mask^b,x,c))
        nxt-=all_cubes
        all_cubes.update(nxt);cur=nxt
    marked={x for x,v in enumerate(table) if v!=offset};g=[];chosen=[]
    options=[]
    for mask,x,c in all_cubes:
        gate,phase=_cube_gate(n,mask,x,c)
        size=1<<(n-mask.bit_count())
        options.append((-size,len(gate),mask,x,c,gate,phase))
    options.sort()
    for _,_,mask,x,c,gate,phase in options:
        members=[i for i in range(1<<n) if i&mask==x]
        if all(i in marked for i in members):
            marked.difference_update(members);g.extend(gate);offset=(offset+phase)%8;chosen.append((mask,x,c))
    if marked:raise ArithmeticError('cube cover uncovered')
    return tuple(g),offset,chosen

def _basic(n,table):
    p=_monomials(n,table);out=[_cand(n,emit_arbitrary(n,p),p.get(0,0),'direct_ANF')]
    off,g=marked_phase(n,table);out.append(_cand(n,g,off,'marked_basis'))
    for i,offset in enumerate(dict.fromkeys((Counter(table).most_common(1)[0][0],table[0],0))):
        g,off,cover=disjoint_cube_cover(n,table,offset)
        q=_cand(n,g,off,'disjoint_cube_'+str(i));q['cube_count']=len(cover)
        out.append(q)
    return out

def crt_factors(n,table):
    """Exact additive CRT residue factorization; no fitted coefficients."""
    N=1<<n
    for M in range(2,N):
        if not all(table[x]==table[x%M] for x in range(M,N)):continue
        for a in range(2,int(math.sqrt(M))+1):
            if M%a:continue
            b=M//a
            if math.gcd(a,b)!=1:continue
            # CRT grid is a permutation of M original residue indices.
            grid={(x%a,x%b):table[x] for x in range(M)}
            a_values=tuple((grid[r,0]-grid[0,0])%8 for r in range(a))
            b_values=tuple(grid[0,r] for r in range(b))
            if all((a_values[x%a]+b_values[x%b])%8==table[x] for x in range(N)):
                yield a,b,tuple(a_values[x%a] for x in range(N)),tuple(b_values[x%b] for x in range(N))

def _chart_candidates(n,table,budget,objective,current,pruned):
    # Deterministic mathematical charts; random baselines are evaluation
    # controls, not silently added to the deployed candidate set.
    chart_specs=[(name,pi,g) for name,rep,pi,g in constant_maps(n) if 'control' not in name]
    if n>=3:
        pb=prime_basis(n)
        chart_specs.append(('prime_bitmask',linear_perm(pb),linear_map_circuit(pb)))
        for name,rep,pi in prime_maps(n):
            if name in ('prime_residue_rank','prime_odd_multiplier'):chart_specs.append((name,pi,None))
    seen=set()
    for name,pi,g in chart_specs:
        key=tuple(pi)
        if key in seen:continue
        seen.add(key)
        if pi==list(range(1<<n)):continue
        if g is None:
            # At least one edge transposition per nontrivial cycle swap.
            # This is only a conservative gate lower bound for our route.
            lower=2*transp_count(pi)
            if lower>budget or objective=='native' and lower>current:
                pruned.append((name,'mapping gate lower bound'));continue
            g=permutation_circuit(n,pi)
        if 2*len(g)>budget or objective=='native' and 2*len(g)>current:
            pruned.append((name,'mapping gate cost'));continue
        for x,y in enumerate(pi):
            if evaluate(g,x)!=(y,0) or evaluate(g[::-1],y)!=(x,0):raise ArithmeticError('mapping certificate')
        mapped=[0]*(1<<n)
        for x,y in enumerate(pi):mapped[y]=table[x]
        basic=_basic(n,mapped)
        q=min(basic,key=lambda x:_key(cost(n,g+x['gates']+g[::-1]),objective))
        c=_cand(n,g+q['gates']+g[::-1],q['global_phase'],'chart_'+name+'+'+q['method'])
        c['mapping_gate_count']=2*len(g);yield c

def _sparse_candidates(n,p,global_phase,term_budget,gate_budget):
    r=synthesize_sparse_phase(n,p.items(),global_phase=global_phase,term_budget=term_budget,gate_budget=gate_budget)
    out=[_cand(n,r['baseline_gates'],global_phase,'R6_direct'),_cand(n,r['gates'],global_phase,'R6_'+r['method'])]
    features=r['discovered_parities']
    if features:
        meter=_Meter(term_budget,50000000);res=dict(p)
        for m,c in features:_expand_parity(res,m,-c,meter)
        tail=_direct(res,gate_budget)
        for name,g in [('moment_independent',_independent(dict(features),gate_budget)),
                       ('moment_shared',_route(n,features,gate_budget,2000000)[0])]:
            if len(g)+len(tail)<=gate_budget:out.append(_cand(n,g+tail,global_phase,name))
    return out

def compile_phase(n,*,table=None,monomials=None,global_phase=0,objective='native',
                  max_ancilla=128,chart_gate_budget=512,beam_budget=700,
                  term_budget=500000,gate_budget=2000000):
    """Compile exactly, rank by explicit objective, return Pareto frontier.

    Small tables <=8 or sparse weighted ANF <=128. Candidate admission is
    resource bounded; only verified selected/retained candidates reported.
    """
    if (table is None)==(monomials is None):raise ValueError('choose one source representation')
    if type(n)!=int or not 1<=n<=128:raise ValueError('width')
    if type(global_phase)!=int or not 0<=global_phase<8:raise ValueError('phase')
    if type(max_ancilla)!=int or not 0<=max_ancilla<=128:raise ValueError('ancilla cap')
    if type(chart_gate_budget)!=int or not 0<=chart_gate_budget<=20000:raise ValueError('chart cap')
    if type(beam_budget)!=int or not 0<=beam_budget<=20000:raise ValueError('beam cap')
    _key(dict.fromkeys(METRICS,0),objective)
    if table is not None:
        if n>8:raise ValueError('table width cap')
        table=tuple(table)
        if len(table)!=1<<n or any(type(v)!=int or not 0<=v<8 for v in table):raise ValueError('Z8 table')
        if global_phase:table=tuple((v+global_phase)%8 for v in table)
        poly=_monomials(n,table);global_phase=poly.pop(0,0)
    else:
        poly={}
        for i,(m,c) in enumerate(monomials):
            if i>=term_budget or type(m)!=int or not 0<m<1<<n or type(c)!=int or not 0<=c<8:raise ValueError('symbolic input')
            poly[m]=(poly.get(m,0)+c)%8
        poly={m:c for m,c in poly.items() if c}
        if n<=8:table=tuple((global_phase+sum(c for m,c in poly.items() if x&m==m))%8 for x in range(1<<n))
        elif not weighted(poly):raise SynthesisLimit('large arbitrary degree unsupported')
    candidates=[];pruned=[]
    if table is not None:
        candidates.extend(_basic(n,table))
        if weighted(poly):
            try:
                q=synthesize_phase_table(n,table,beam_width=12,max_depth=4,candidate_budget=beam_budget)
                candidates.append(_cand(n,q['gates'],q['global_phase'],'R5_'+q['method']))
            except SynthesisLimit as e:pruned.append(('R5',str(e)))
        for a,b,t1,t2 in crt_factors(n,table):
            x=min(_basic(n,t1),key=lambda q:_key(q['cost'],objective))
            y=min(_basic(n,t2),key=lambda q:_key(q['cost'],objective))
            candidates.append(_cand(n,x['gates']+y['gates'],(x['global_phase']+y['global_phase'])%8,f'CRT_{a}x{b}'))
    if weighted(poly):
        try:candidates.extend(_sparse_candidates(n,poly,global_phase,term_budget,gate_budget))
        except SynthesisLimit as e:pruned.append(('R6',str(e)))
    if table is not None and chart_gate_budget:
        current=min((q['cost']['native_gates'] for q in candidates if q['cost']['ancilla']<=max_ancilla),default=gate_budget)
        candidates.extend(_chart_candidates(n,table,chart_gate_budget,objective,current,pruned))
    accepted=[];seen={}
    for q in candidates:
        if q['cost']['ancilla']>max_ancilla or q['cost']['native_gates']>gate_budget:
            pruned.append((q['method'],'resource cap'));continue
        key=(q['gates'],q['global_phase'])
        if key in seen:
            seen[key]['equivalent_methods'].append(q['method']);continue
        try:
            q['certificate']=verify_table(n,table,q['gates'],q['global_phase']) if table is not None else verify_sparse_phase(n,poly.items(),q['gates'],global_phase=global_phase,circuit_global_phase=q['global_phase'],term_budget=term_budget)
        except SynthesisLimit as e:pruned.append((q['method'],str(e)));continue
        q['equivalent_methods']=[q['method']];seen[key]=q;accepted.append(q)
    if not accepted:raise SynthesisLimit('no certified candidate within caps')
    best=min(accepted,key=lambda q:_key(q['cost'],objective))
    front=[q for q in accepted if not any(dominates(r['cost'],q['cost']) for r in accepted)]
    return {**best,'objective':objective,'candidate_costs':{m:q['cost'] for q in accepted for m in q['equivalent_methods']},
            'pareto_frontier':[{k:q[k] for k in ('method','cost','gates','global_phase','certificate')} for q in front],
            'candidate_pruned':pruned,'verified_candidates':len(accepted),
            'source_representation':'table' if table is not None else 'sparse'}
