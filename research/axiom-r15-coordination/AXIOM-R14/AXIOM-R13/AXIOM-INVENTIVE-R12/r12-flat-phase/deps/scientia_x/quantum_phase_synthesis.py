"""Bounded exact synthesis of a diagonal Z8 phase action from its basis table.

Derives finite-difference coefficients, searches reversible XOR coordinate
charts, and separately synthesizes a reusable parity-feature network.
No circuit-family label, hidden generating basis, or approximate equivalence
is supplied. The chosen network carries an exhaustive original-basis
certificate, and the direct monomial baseline remains an admitted fallback.
"""
import hashlib
import itertools

class SynthesisLimit(ValueError):
    """The input or search is outside the declared exact synthesis domain."""

def _bits(m):
    while m:
        v=m&-m;yield v.bit_length()-1;m^=v

def _add(p,m,c):
    v=(p.get(m,0)+c)&7
    if v:p[m]=v
    else:p.pop(m,None)

def _monomials(n,phases):
    """Boolean Möbius differences, over Z/8."""
    a=list(phases)
    for j in range(n):
        bit=1<<j
        for m in range(1<<n):
            if m&bit:a[m]=(a[m]-a[m^bit])&7
    return {m:c for m,c in enumerate(a) if c}

def _validate(n,phases):
    if type(n)!=int or not 1<=n<=8:raise SynthesisLimit("width 1..8")
    a=tuple(phases)
    if len(a)!=1<<n or any(type(c)!=int or not 0<=c<8 for c in a):
        raise SynthesisLimit("expected exactly 2^n Z8 exponents")
    p=_monomials(n,a)
    for m,c in p.items():
        d=m.bit_count()
        if d>3 or d==3 and c!=4 or d==2 and c%2:
            raise SynthesisLimit("outside admitted diagonal Z8 hierarchy")
    return a,p

def _direct(p):
    """Compile monomial coefficients, including controlled-S via parity."""
    g=[]
    for m,c in sorted(p.items()):
        z=tuple(_bits(m));d=len(z)
        if d==0:continue
        if d==1:g.append(('P8',z[0],c))
        elif d==2:
            a,b=z
            if c==4:g.append(('CZ',a,b))
            else:
                k=c//2
                g.extend((('P8',a,k),('P8',b,k),('CX',a,b),('P8',b,(-k)%8),('CX',a,b)))
        elif d==3 and c==4:g.append(('CCZ',*z))
        else:raise ArithmeticError("invalid transformed monomial")
    return tuple(g)

def _transform(p,control,target):
    # Input coordinate target = new_target XOR new_control. Multiplication
    # by x_t+x_c-2*x_t*x_c gives exact substitution in Boolean ring.
    a,b=1<<control,1<<target;q={}
    for m,c in p.items():
        if m&b:
            r=m^b
            _add(q,m,c);_add(q,r|a,c);_add(q,m|a,-2*c)
        else:_add(q,m,c)
    return q

def _score(n,g):
    depth=[0]*n;two=three=odd=0
    for op,*q in g:
        if op=='P8':odd+=q[1]&1;q=q[:1]
        elif op=='CCZ':three+=1
        else:two+=1
        level=1+max(depth[i] for i in q)
        for i in q:depth[i]=level
    # A logical CCZ is charged six CNOT-equivalent entanglers and seven
    # T-equivalent phases, as explicit proxy, not a physical implementation.
    return {'gates':len(g),'depth':max(depth,default=0),'two_wire':two,
            'three_wire':three,'t_proxy':odd+7*three,
            'entangler_proxy':two+6*three,'ancilla':0,'width':n}

def _objective(cost):
    # Transparent fixed order. Native gate count first, then conservative
    # entangler proxy and depth; no admission based on simulated wall time.
    return (cost['gates'],cost['entangler_proxy'],cost['depth'],cost['t_proxy'])

def _candidate(n,g,global_phase,method,transform=()):
    return {'gates':tuple(g),'global_phase':global_phase,'method':method,
            'coordinate_transform':tuple(transform),'cost':_score(n,g)}

def _coord_search(n,p,beam_width,max_depth,budget):
    identity=tuple(1<<j for j in range(n));root=_candidate(n,_direct(p),p.get(0,0),'direct')
    best=root;beam=[(identity,p,tuple())];seen={identity:0};count=0
    for depth in range(1,max_depth+1):
        next_beam=[]
        for rows,poly,path in beam:
            for a,b in itertools.permutations(range(n),2):
                newrows=list(rows);newrows[b]^=newrows[a];newrows=tuple(newrows)
                if newrows in seen and seen[newrows]<=depth:continue
                if count>=budget:return best,count
                count+=1;seen[newrows]=depth
                q=_transform(poly,a,b);newpath=path+(('CX',a,b),)
                middle=_direct(q);g=newpath+middle+newpath[::-1]
                cand=_candidate(n,g,q.get(0,0),'xor-coordinate',newpath)
                if _objective(cand['cost'])<_objective(best['cost']):best=cand
                # Search can explore intermediate charts whose full circuit
                # still loses; unwrapped phase cost guides the beam.
                raw=_score(n,middle)
                rank=(_objective(raw),_objective(cand['cost']),newrows)
                next_beam.append((rank,newrows,q,newpath))
        next_beam.sort(key=lambda t:t[0])
        beam=[(r,p,g) for _,r,p,g in next_beam[:beam_width]]
        if not beam:break
    return best,count

def _parities(p):
    # 2^(d-1) product = alternating sum of all nonempty subset parities.
    # This coefficient identity applies to every admitted degree<=3 term.
    q={}
    for m,c in p.items():
        d=m.bit_count()
        if not d:continue
        k=c//(1<<(d-1));s=m
        while s:
            _add(q,s,k if s.bit_count()%2 else -k)
            s=(s-1)&m
    return q

def _independent_parity(n,p):
    # Stronger baseline than only direct monomials: every canonical parity
    # gets its own compute-rotate-uncompute CNOT chain, without reuse.
    g=[]
    for mask,c in sorted(_parities(p).items()):
        v=tuple(_bits(mask));target=v[-1]
        path=[('CX',j,target) for j in v[:-1]]
        g.extend(path+[('P8',target,c)]+path[::-1])
    return _candidate(n,g,p.get(0,0),'independent-parity')

def _coordinates(rows):
    # Table of every GF2 coordinate expression: width <= 8 bounds the
    # exhaustive inverse map to 256 entries.
    inv={0:0}
    for i,r in enumerate(rows):
        inv.update({v^r:m|(1<<i) for v,m in list(inv.items())})
    if len(inv)!=1<<len(rows):raise ArithmeticError("noninvertible chart")
    return inv

def _restore(rows):
    # Gauss-Jordan row operations from current wire basis back to identity.
    rows=list(rows);g=[];n=len(rows)
    def cx(a,b):rows[b]^=rows[a];g.append(('CX',a,b))
    for j in range(n):
        pivot=next(k for k in range(j,n) if rows[k]>>j&1)
        if pivot!=j:cx(j,pivot);cx(pivot,j);cx(j,pivot)
        for k in range(n):
            if k!=j and rows[k]>>j&1:cx(j,k)
    if rows!=[1<<j for j in range(n)]:raise ArithmeticError("basis restoration")
    return tuple(g)

def _parity_network(n,p):
    pending=_parities(p);rows=[1<<j for j in range(n)];g=[];ops=[]
    def emit(j):
        if rows[j] in pending:g.append(('P8',j,pending.pop(rows[j])))
    for j in range(n):emit(j)
    while pending:
        inv=_coordinates(rows)
        # Discover a missing parity with minimum XOR distance to a current
        # wire; tie-break by intermediate required features, then mask.
        options=[]
        for feature in sorted(pending):
            expr=inv[feature]
            for target in _bits(expr):
                controls=tuple(_bits(expr^(1<<target)))
                cur=rows[target];hits=0
                remaining=list(controls);order=[]
                while remaining:
                    a=min(remaining,key=lambda q:(cur^rows[q] not in pending,q))
                    remaining.remove(a);order.append(a);cur^=rows[a]
                    hits+=cur in pending
                options.append((len(controls),-hits,feature,target,tuple(order)))
        _,_,_,target,order=min(options)
        if not order:raise ArithmeticError("unemitted represented feature")
        for a in order:
            rows[target]^=rows[a];gate=('CX',a,target);g.append(gate);ops.append(gate);emit(target)
    inverse=tuple(reversed(ops));restore=_restore(rows)
    suffix=min((inverse,restore),key=lambda q:(_objective(_score(n,q)),q))
    return _candidate(n,g+list(suffix),p.get(0,0),'shared-parity',ops)

def basis_certificate(n,phases,gates,global_phase):
    """Independent executable classical basis evaluator for emitted unitary."""
    checked=0;digest=hashlib.sha256()
    for x,want in enumerate(phases):
        y=x;e=global_phase
        for op,*q in gates:
            if op=='P8':e+=q[1]*((y>>q[0])&1)
            elif op=='CX':y^=((y>>q[0])&1)<<q[1]
            elif op in ('CZ','CCZ'):
                if all(y>>j&1 for j in q):e+=4
            else:raise ArithmeticError("unexpected emitted gate")
        if y!=x or e%8!=want:raise ArithmeticError("basis certificate mismatch")
        digest.update(bytes((x,e%8)));checked+=1
    return {'checked_basis_states':checked,'phase_table_sha256':hashlib.sha256(bytes(phases)).hexdigest(),
            'basis_action_sha256':digest.hexdigest(),'global_phase_preserved':True}

def synthesize_phase_table(n,phases,*,beam_width=12,max_depth=4,candidate_budget=2500):
    """Discover exact candidates; direct fallback is always retained.

    Width<=8, bounded coordinate search. Parity extraction/route always runs
    on admitted inputs, with at most 2^n-1 target features, n-1 transitions
    per target. Native gate count is the primary objective, not a hardware
    timing claim. Returned global exponent must multiply the emitted circuit
    by zeta8**global_phase; it is deliberately not discarded.
    """
    if type(beam_width)!=int or not 1<=beam_width<=64 or type(max_depth)!=int or not 0<=max_depth<=8 or type(candidate_budget)!=int or not 0<=candidate_budget<=20000:
        raise SynthesisLimit("search limits")
    a,p=_validate(n,phases)
    baseline=_candidate(n,_direct(p),p.get(0,0),'direct')
    chart,explored=_coord_search(n,p,beam_width,max_depth,candidate_budget)
    independent=_independent_parity(n,p)
    parity=_parity_network(n,p)
    candidates=(baseline,independent,chart,parity)
    best=min(candidates,key=lambda c:_objective(c['cost']))
    # Certify all candidates; search score never substitutes for equivalence.
    certificates={c['method']:basis_certificate(n,a,c['gates'],c['global_phase']) for c in candidates}
    return {**best,'baseline_gates':baseline['gates'],'baseline_global_phase':baseline['global_phase'],
            'baseline_cost':baseline['cost'],'independent_parity_cost':independent['cost'],'candidate_costs':{c['method']:c['cost'] for c in candidates},
            'candidates_explored':explored,'candidate_budget':candidate_budget,
            'certificate':certificates[best['method']],'candidate_certificates':certificates,
            'limits':{'beam_width':beam_width,'max_depth':max_depth,'candidate_budget':candidate_budget},
            'phase_monomials':len(p)-(0 in p),'parity_features':len(_parities(p))}
