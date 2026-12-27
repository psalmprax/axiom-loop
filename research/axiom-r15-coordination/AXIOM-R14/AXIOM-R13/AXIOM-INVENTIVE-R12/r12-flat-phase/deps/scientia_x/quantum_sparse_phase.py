"""Sparse weighted phase synthesis by exact GF(2) moment decomposition.

Input is a Z8 Boolean monomial polynomial, not a truth table. Recover
independent hidden odd parity features by simultaneous projections of a
third-order binary moment tensor, route them through reversible XOR charts,
and verify the emitted circuit coefficient-by-coefficient.
"""
import hashlib
import itertools
import json
from .quantum_phase_synthesis import SynthesisLimit,_bits,_add,_score,_objective

def _digest(obj):
    return hashlib.sha256(json.dumps(obj,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def _span(vectors):
    basis={}
    for v in vectors:
        while v:
            j=v.bit_length()-1
            if j in basis:v^=basis[j]
            else:basis[j]=v;break
    return tuple(basis.values())

def _inspan(v,basis):
    rows={x.bit_length()-1:x for x in basis}
    while v:
        j=v.bit_length()-1
        if j not in rows:return False
        v^=rows[j]
    return True

def _matvec(rows,v):
    return sum(((r&v).bit_count()&1)<<i for i,r in enumerate(rows))

def _rowprod(v,rows):
    out=0
    for j in _bits(v):out^=rows[j]
    return out

def _inverse(rows):
    n=len(rows);a=list(rows);b=[1<<i for i in range(n)]
    for j in range(n):
        k=next((k for k in range(j,n) if a[k]>>j&1),None)
        if k is None:return None
        a[j],a[k]=a[k],a[j];b[j],b[k]=b[k],b[j]
        for k in range(n):
            if k!=j and a[k]>>j&1:a[k]^=a[j];b[k]^=b[j]
    return tuple(b)

class _Meter:
    def __init__(self,terms,work):
        self.terms=terms;self.limit=work;self.work=0;self.peak=0
    def add(self,p,m,c):
        self.work+=1
        if self.work>self.limit:raise SynthesisLimit('symbolic work budget exceeded')
        _add(p,m,c);self.peak=max(self.peak,len(p))
        if len(p)>self.terms:raise SynthesisLimit('symbolic term budget exceeded')

def _expand_parity(p,mask,c,meter):
    """Expand c XOR(mask) as weighted squarefree monomials modulo 8."""
    v=tuple(_bits(mask))
    for degree,coeff in ((1,c),(2,-2*c),(3,4*c)):
        if coeff%8:
            for js in itertools.combinations(v,degree):
                meter.add(p,sum(1<<j for j in js),coeff)

def _normalize(n,monomials,global_phase,term_budget):
    if type(n)!=int or not 1<=n<=128:raise SynthesisLimit('width 1..128')
    if type(global_phase)!=int or not 0<=global_phase<8:raise SynthesisLimit('global phase Z8')
    p={}
    for k,item in enumerate(monomials):
        if k>=term_budget:raise SynthesisLimit('input term budget exceeded')
        m,c=item
        if type(m)!=int or not 1<=m<1<<n or type(c)!=int or not 0<=c<8:raise SynthesisLimit('invalid symbolic monomial')
        _add(p,m,c)
    for m,c in p.items():
        d=m.bit_count()
        if d>3 or d==3 and c!=4 or d==2 and c%2:raise SynthesisLimit('outside weighted degree hierarchy')
    return p

def _pair_moment(n,p):
    rows=[0]*n
    for m,c in p.items():
        if m.bit_count()==1 and c&1:
            i=m.bit_length()-1;rows[i]|=m
        elif m.bit_count()==2 and (c>>1)&1:
            i,j=_bits(m);rows[i]|=1<<j;rows[j]|=1<<i
    return tuple(rows)

def _recover(n,p,meter):
    """Return discovered odd parity (mask,coefficient) and exact residual.

    For independent parity supports columns V, M=V V^T, and Q_k=V_I
    diag(V[k,:]) V_I^T on a full-rank row index set I. Hence Q_k M_I^-1
    are commuting idempotents with eigenprojector signatures giving V.
    This is a conservative structural admission test, not a general
    tensor-decomposition algorithm.
    """
    M=_pair_moment(n,p);I=[];basis={}
    for i,m in enumerate(M):
        v=m
        while v:
            j=v.bit_length()-1
            if j in basis:v^=basis[j]
            else:basis[j]=v;I.append(i);break
    r=len(I)
    if not r:return (),dict(p),{'status':'zero-pair-rank','rank':0}
    compact=lambda row:sum(((row>>i)&1)<<j for j,i in enumerate(I))
    MI=tuple(compact(M[i]) for i in I);inv=_inverse(MI)
    if inv is None:return (),dict(p),{'status':'singular-principal','rank':r}
    subspaces=[(tuple(1<<j for j in range(r)),0)]
    for k in range(n):
        # Repeated-index third moments are pair moments; distinct
        # triples are cubic bit-plane coefficients.
        Q=[]
        for i in I:
            v=0
            for jdx,j in enumerate(I):
                if i==j:t=(M[i]>>k)&1
                elif i==k or j==k:t=(M[i]>>j)&1
                else:t=(p.get((1<<i)|(1<<j)|(1<<k),0)>>2)&1
                v|=t<<jdx
            Q.append(v)
        A=tuple(_rowprod(v,inv) for v in Q)
        out=[]
        for B,sig in subspaces:
            projected=tuple(_matvec(A,v) for v in B)
            if any(not _inspan(u,B) or _matvec(A,u)!=u for u in projected):
                return (),dict(p),{'status':'projection-obstruction','rank':r,'wire':k}
            one=_span(projected);zero=_span(u^v for u,v in zip(projected,B))
            if len(one)+len(zero)!=len(B):
                return (),dict(p),{'status':'projection-rank-obstruction','rank':r,'wire':k}
            if zero:out.append((zero,sig))
            if one:out.append((one,sig|(1<<k)))
        subspaces=out
    masks=tuple(sorted(sig for B,sig in subspaces if len(B)==1 and sig))
    if len(masks)!=r or len(set(masks))!=r or len(_span(masks))!=r:
        return (),dict(p),{'status':'unresolved-eigenspaces','rank':r}
    # Independent parity signatures provide dual evaluation coordinates.
    # This fixes coefficients exactly for pure hidden parity instances.
    # For mixed instances the remaining exact polynomial is retained.
    dual=_inverse(tuple(compact(m) for m in masks))
    if dual is None:return (),dict(p),{'status':'noninvertible-dual','rank':r}
    features=[];res=dict(p)
    for j,m in enumerate(masks):
        x=sum(((row>>j)&1)<<i for row,i in zip(dual,I))
        c=sum(v for t,v in p.items() if x&t==t)%8
        if not c&1:return (),dict(p),{'status':'odd-coefficient-obstruction','rank':r}
        features.append((m,c));_expand_parity(res,m,-c,meter)
    if any((m.bit_count()==1 and c&1) or (m.bit_count()==2 and c%4!=0) or m.bit_count()==3 for m,c in res.items()):
        return (),dict(p),{'status':'full-moment-obstruction','rank':r}
    return tuple(features),res,{'status':'admitted','rank':r,'features':len(features),'residual_terms':len(res)}

def _direct(p,gate_budget):
    gates=[]
    for m,c in sorted(p.items()):
        z=tuple(_bits(m));d=len(z)
        if d==1:gates.append(('P8',z[0],c))
        elif d==2:
            a,b=z
            if c==4:gates.append(('CZ',a,b))
            else:
                k=c//2;gates.extend((('P8',a,k),('P8',b,k),('CX',a,b),('P8',b,-k%8),('CX',a,b)))
        elif d==3:gates.append(('CCZ',*z))
        if len(gates)>gate_budget:raise SynthesisLimit('gate budget exceeded')
    return tuple(gates)

def _canonical_parities(p,meter):
    q={}
    for m,c in p.items():
        k=c//(1<<(m.bit_count()-1));s=m
        while s:
            meter.add(q,s,k if s.bit_count()&1 else -k)
            s=(s-1)&m
    return q

def _independent(parities,gate_budget):
    g=[]
    for m,c in sorted(parities.items()):
        v=tuple(_bits(m));t=v[-1];path=[('CX',j,t) for j in v[:-1]]
        g.extend(path+[('P8',t,c)]+path[::-1])
        if len(g)>gate_budget:raise SynthesisLimit('gate budget exceeded')
    return tuple(g)

def _restore(rows):
    n=len(rows);rows=list(rows);g=[]
    def cx(a,b):rows[b]^=rows[a];g.append(('CX',a,b))
    for j in range(n):
        k=next(k for k in range(j,n) if rows[k]>>j&1)
        if k!=j:cx(j,k);cx(k,j);cx(j,k)
        for k in range(n):
            if k!=j and rows[k]>>j&1:cx(j,k)
    if rows!=[1<<i for i in range(n)]:raise ArithmeticError('coordinate restore')
    return tuple(g)

def _route(n,features,gate_budget,route_budget):
    """Bitset inverse-coordinate route; never enumerates 2^n expressions."""
    pending=dict(features);expr={m:m for m in pending}
    rows=[1<<j for j in range(n)];g=[];ops=[];work=0
    def emit(j):
        m=rows[j]
        if m in pending:g.append(('P8',j,pending.pop(m)));expr.pop(m)
    for j in range(n):emit(j)
    while pending:
        work+=len(pending)
        if work>route_budget:raise SynthesisLimit('parity routing budget exceeded')
        m=min(pending,key=lambda m:(expr[m].bit_count(),m));v=expr[m]
        # Choose a target whose immediate intermediate mask is also pending,
        # otherwise use the smallest wire; all choices preserve invertibility.
        targets=tuple(_bits(v))
        t=min(targets,key=lambda t:(not any(rows[t]^rows[a] in pending for a in targets if a!=t),t))
        remaining=set(targets)-{t}
        while remaining:
            a=min(remaining,key=lambda a:(rows[t]^rows[a] not in pending,a));remaining.remove(a)
            rows[t]^=rows[a];gate=('CX',a,t);g.append(gate);ops.append(gate)
            work+=len(expr)
            if work>route_budget:raise SynthesisLimit('parity routing budget exceeded')
            for k,e in expr.items():
                if e>>t&1:expr[k]=e^(1<<a)
            emit(t)
            if len(g)>gate_budget:raise SynthesisLimit('gate budget exceeded')
    suffix=min((tuple(reversed(ops)),_restore(rows)),key=lambda q:(_objective(_score(n,q)),q))
    if len(g)+len(suffix)>gate_budget:raise SynthesisLimit('gate budget exceeded')
    return tuple(g)+suffix,work

def verify_sparse_phase(n,monomials,gates,*,global_phase=0,circuit_global_phase=None,term_budget=500000,work_budget=50000000):
    """Independent coefficient reconstruction along actual emitted wires.

    Unlike moment discovery, this algebraic replay never uses a candidate's
    claimed support or factorization. It reconstructs every monomial directly
    from gate semantics and rejects a nonidentity output-coordinate map.
    """
    p=_normalize(n,monomials,global_phase,term_budget);q={};meter=_Meter(term_budget,work_budget)
    if circuit_global_phase is not None and (type(circuit_global_phase)!=int or circuit_global_phase!=global_phase):
        raise ArithmeticError('global phase certificate mismatch')
    rows=[1<<i for i in range(n)]
    for op,*v in gates:
        if op not in ('CX','P8','CZ','CCZ') or len(v)!=(3 if op=='CCZ' else 2):raise SynthesisLimit('malformed emitted gate')
        wires=v[:1] if op=='P8' else v
        if len(set(wires))!=len(wires) or any(type(j)!=int or not 0<=j<n for j in wires):raise SynthesisLimit('malformed emitted wires')
        if op=='P8' and (type(v[1])!=int or not 0<=v[1]<8):raise SynthesisLimit('malformed emitted phase')
        if op=='CX':
            a,b=v;rows[b]^=rows[a]
        elif op=='P8':
            j,c=v;_expand_parity(q,rows[j],c,meter)
        elif op in ('CZ','CCZ'):
            # 4 times a product of mod2 parities: each Cartesian tuple
            # contributes one squarefree monomial over Z8.
            for js in itertools.product(*(tuple(_bits(rows[j])) for j in v)):
                m=0
                for j in js:m|=1<<j
                meter.add(q,m,4)
        else:raise SynthesisLimit('unsupported emitted gate')
    if rows!=[1<<i for i in range(n)] or q!=p:raise ArithmeticError('symbolic phase certificate mismatch')
    return {'verified':True,'identity_output_coordinates':True,'global_phase':global_phase,
            'source_sha256':_digest((n,global_phase,sorted(p.items()))),'gate_sha256':_digest(gates),
            'coefficient_count':len(p),'symbolic_work':meter.work,'peak_symbolic_terms':meter.peak,'full_truth_table_entries':0}

def synthesize_sparse_phase(n,monomials,*,global_phase=0,term_budget=500000,
                            work_budget=50000000,gate_budget=2000000,route_budget=2000000):
    """Discover and certify large exact symbolic phase circuits.

    Caps apply before emission: direct baseline must fit; structural or routing
    failure is explicitly recorded and direct/independent fallback retained.
    """
    for v,cap in ((term_budget,1000000),(work_budget,100000000),(gate_budget,3000000),(route_budget,10000000)):
        if type(v)!=int or not 1<=v<=cap:raise SynthesisLimit('invalid sparse synthesis resource cap')
    p=_normalize(n,monomials,global_phase,term_budget);meter=_Meter(term_budget,work_budget)
    baseline=_direct(p,gate_budget);candidates={'direct':baseline};rejected={}
    try:
        canonical=_canonical_parities(p,meter)
        candidates['independent-parity']=_independent(canonical,gate_budget)
    except SynthesisLimit as e:rejected['independent-parity']=str(e)
    discovery={'status':'budget-rejected'};features=();res=p;route_work=0
    try:
        features,res,discovery=_recover(n,p,meter)
        if features:
            tail=_direct(res,gate_budget)
            g=_independent(dict(features),gate_budget)
            if len(g)+len(tail)<=gate_budget:candidates['recovered-independent']=g+tail
            routed,route_work=_route(n,features,gate_budget,route_budget)
            if len(routed)+len(tail)<=gate_budget:candidates['recovered-routed']=routed+tail
    except SynthesisLimit as e:rejected['recovered-routed']=str(e)
    costs={name:_score(n,g) for name,g in candidates.items()}
    # Verify both the chosen network and direct baseline with fresh symbolic
    # meters; a candidate that cannot be certified is not emitted.
    chosen=min(candidates,key=lambda k:_objective(costs[k]))
    try:certificate=verify_sparse_phase(n,p.items(),candidates[chosen],global_phase=global_phase,term_budget=term_budget,work_budget=work_budget)
    except SynthesisLimit as e:
        rejected[chosen]=str(e);chosen='direct'
        certificate=verify_sparse_phase(n,p.items(),baseline,global_phase=global_phase,term_budget=term_budget,work_budget=work_budget)
    base_cert=verify_sparse_phase(n,p.items(),baseline,global_phase=global_phase,term_budget=term_budget,work_budget=work_budget)
    return {'n':n,'method':chosen,'gates':candidates[chosen],'global_phase':global_phase,'cost':costs[chosen],
            'baseline_gates':baseline,'baseline_cost':costs['direct'],'candidate_costs':costs,'candidate_rejections':rejected,
            'baseline_certificate':base_cert,'certificate':certificate,'discovery':discovery,'discovered_parities':features,
            'residual_terms':len(res),'route_work':route_work,'discovery_work':meter.work,'peak_discovery_terms':meter.peak}
