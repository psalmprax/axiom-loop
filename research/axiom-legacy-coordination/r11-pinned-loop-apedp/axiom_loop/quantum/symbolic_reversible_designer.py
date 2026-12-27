"""R6: compact symbolic invariant-control synthesis on 1..128 active wires.

Exact square-free Boolean ANF over GF(2), no truth-table enumeration.
Independent symbolic polynomial proof mandatory. Phase-free gates only.
"""
from collections import Counter
from itertools import combinations
from . import virtual_portfolio as vp, reversible_designer as local
from .model import digest

class SymbolicLimit(RuntimeError):pass


def canonical(n,g):
    g=vp.validate(n,g)
    if n>128 or any(op not in local.ALPHABET for op,*_ in g):raise ValueError('symbolic phase-free domain 1..128 wires')
    return g


def propagate(n,g,*,term_cap=100000,work_cap=5_000_000):
    """Sparse Boolean polynomial circuit semantics; monomials are wire bitmasks."""
    if type(term_cap) is not int or type(work_cap) is not int or not n<=term_cap<=1_000_000 or not 1<=work_cap<=20_000_000:raise ValueError('symbolic budgets')
    out=[{1<<i} for i in range(n)];total=n;peak=n;work=0;products=0
    for op,*q in g:
        if op=='SWAP':a,b=q;out[a],out[b]=out[b],out[a];work+=1
        else:
            t=q[-1];old=out[t]
            if op=='X':delta={0};work+=1
            elif op=='CX':delta=out[q[0]];work+=len(delta)
            elif op=='CCX':
                a,b=(out[i] for i in q[:-1]);pairs=len(a)*len(b);work+=pairs;products+=pairs
                if work>work_cap:raise SymbolicLimit('symbolic product work cap')
                delta=set()
                for x in a:
                    for y in b:
                        z=x|y
                        if z in delta:delta.remove(z)
                        else:delta.add(z)
                        if len(delta)>term_cap:raise SymbolicLimit('symbolic temporary term cap')
            else:raise ValueError('phaseful gate')
            new=old^delta;total+=len(new)-len(old);out[t]=new;peak=max(peak,total)
            if total>term_cap:raise SymbolicLimit('symbolic live term cap')
        if work>work_cap:raise SymbolicLimit('symbolic work cap')
    pol=tuple(tuple(sorted(q)) for q in out)
    return pol,{'live_terms':total,'peak_live_terms':peak,'symbolic_work':work,'product_pairs':products,'degree':max((m.bit_count() for a in pol for m in a),default=0)}


def vector_coefficients(polys):
    a={}
    for i,poly in enumerate(polys):
        for mask in poly:a[mask]=a.get(mask,0)|(1<<i)
    return a


def bits(x):
    while x:
        b=x&-x;yield b.bit_length()-1;x^=b


def apply_linear(cols,x):
    y=0
    for i in bits(x):y^=cols[i]
    return y


def rows_from_cols(cols):
    rows=[0]*len(cols)
    for j,c in enumerate(cols):
        for i in bits(c):rows[i]|=1<<j
    return rows


def invert(cols):
    n=len(cols);a=[r|(1<<(i+n)) for i,r in enumerate(rows_from_cols(cols))]
    for j in range(n):
        p=next((k for k in range(j,n) if a[k]>>j&1),None)
        if p is None:raise ValueError('singular affine map')
        a[j],a[p]=a[p],a[j]
        for i in range(n):
            if i!=j and a[i]>>j&1:a[i]^=a[j]
    return rows_from_cols([x>>n for x in a])


def eliminate_linear(cols,order,add):
    n=len(cols);a=rows_from_cols(cols);remaining=set(order);g=[]
    for j in order:
        if not a[j]>>j&1:
            choices=[p for p in remaining if p!=j and a[p]>>j&1]
            if not choices:raise ValueError('singular linear map')
            p=min(choices,key=lambda p:(a[p].bit_count(),p))
            if add:a[j]^=a[p];g.append(('CX',p,j))
            else:a[j],a[p]=a[p],a[j];g.append(('SWAP',min(p,j),max(p,j)))
        for i in range(n):
            if i!=j and a[i]>>j&1:a[i]^=a[j];g.append(('CX',j,i))
        remaining.remove(j)
    if a!=[1<<i for i in range(n)]:raise ArithmeticError('linear elimination')
    return g[::-1]


def linear_gates(cols):
    n=len(cols);options=[]
    for orientation,m in enumerate((cols,rows_from_cols(cols))):
        for order in (list(range(n)),list(reversed(range(n)))):
            for add in (False,True):
                g=eliminate_linear(m,order,add)
                if orientation:g=[('CX',v,u) if op=='CX' else (op,u,v) for op,u,v in g[::-1]]
                options.append(g)
    return min(options,key=lambda g:local.score(n,g))


def polar_rows(a,n):
    rows={}
    for m,v in a.items():
        if m.bit_count()!=2:continue
        i,j=tuple(bits(m))
        for k in bits(v):
            rows[(k,i)]=rows.get((k,i),0)|(1<<j)
            rows[(k,j)]=rows.get((k,j),0)|(1<<i)
    return sorted(set(rows.values()))


def radical(rows,n,order):
    """RREF in selected pivot order; return unit complement and sparse kernel."""
    a=list(rows);piv=[];at=0
    for j in order:
        p=next((k for k in range(at,len(a)) if a[k]>>j&1),None)
        if p is None:continue
        a[at],a[p]=a[p],a[at]
        for i in range(len(a)):
            if i!=at and a[i]>>j&1:a[i]^=a[at]
        piv.append(j);at+=1
        if at==len(a):break
    free=[j for j in range(n) if j not in set(piv)];K=[]
    for j in free:
        k=(1<<j)|sum(1<<p for p,row in zip(piv,a) if row>>j&1);K.append(k)
    if any((row & k).bit_count()%2 for row in rows for k in K):raise ArithmeticError('radical proof premise')
    return piv,free,K


def eval_coeff(a,x):
    y=0
    for m,v in a.items():
        if x&m==m:y^=v
    return y


class Span:
    def __init__(self):self.p={}
    def add(self,x,y=0):
        while x:
            k=x.bit_length()-1
            if k in self.p:u,v=self.p[k];x^=u;y^=v
            else:self.p[k]=(x,y);return True
        return False
    def solve(self,x):
        y=0
        while x:
            k=x.bit_length()-1
            if k not in self.p:raise ValueError('nonlinear output outside radical translation image')
            u,v=self.p[k];x^=u;y^=v
        return y


def target_assignment(K,free):
    """Perfect matching of basis columns to nonzero free coordinates."""
    match={}
    def place(i,seen):
        for j in free:
            if j in seen or not K[i]>>j&1:continue
            seen.add(j)
            if j not in match or place(match[j],seen):match[j]=i;return True
        return False
    for i in range(len(K)):
        if not place(i,set()):raise ArithmeticError('target basis matching')
    return [K[match[j]] for j in free]


def _aligned_variants(a,n,piv,free,C,rows,hint=None):
    K=[C[j] for j in free];D=Span();b=a.get(0,0)
    for k in K:
        if not D.add(eval_coeff(a,k)^b,k):raise ArithmeticError('noninjective radical translation')
    # The complement may be a non-unit source-derived basis. Evaluate only
    # its pair polarizations. Bound coordinate transport work before doing it.
    if len(piv)*(len(piv)-1)//2*len(a)>2_000_000 and any(C[i]!=(1<<i) for i in piv):
        yield None,{'reason':'coordinate transport work cap','control_rank':len(piv)};return
    ev={i:eval_coeff(a,C[i]) for i in piv}
    qv=Counter(_pair(a,C,i,j,ev,b) for i,j in combinations(piv,2));qv.pop(0,None)
    try:directions=[(D.solve(q),count) for q,count in qv.items()]
    except ValueError as e:
        yield None,{'reason':str(e),'control_rank':len(piv)};return
    proposals=[K];Ci=invert(C)
    for sort in (lambda z:(-z[1],z[0].bit_count(),z[0]),lambda z:(z[0].bit_count(),-z[1],z[0])):
        span=Span();kset=[]
        for k in [x for x,c in sorted(directions,key=sort)]+K:
            if span.add(k):kset.append(k)
            if len(kset)==len(K):break
        coords=[apply_linear(Ci,k) for k in kset]
        proposals.append([apply_linear(C,v) for v in target_assignment(coords,free)])
    for ks in proposals:
        cols=C[:]
        for j,k in zip(free,ks):cols[j]=k
        prefix_hint=None
        if hint is not None:
            # Reuse actual source affine frame realization, plus only the
            # additional exact target-coordinate remap. All gates counted.
            ii=invert(cols);delta=[apply_linear(ii,c) for c in C]
            prefix_hint=hint+linear_gates(delta)
        yield (piv,free,cols,prefix_hint),None


def _pair(a,C,i,j,ev,b):
    if C[i]==1<<i and C[j]==1<<j:return a.get((1<<i)|(1<<j),0)
    return eval_coeff(a,C[i]^C[j])^ev[i]^ev[j]^b


def source_frames(n,g,rows):
    nonlinear=[i for i,x in enumerate(g) if x[0]=='CCX'];wanted=set()
    if nonlinear:wanted={nonlinear[0],nonlinear[len(nonlinear)//2],nonlinear[-1]}
    a=[1<<i for i in range(n)];linear=[];frames=[]
    for t,(op,*q) in enumerate(g):
        if t in wanted:
            C=invert(rows_from_cols(a));free=[i for i,c in enumerate(C) if all((row&c).bit_count()%2==0 for row in rows)];piv=[i for i in range(n) if i not in set(free)]
            # A source frame qualifies only if coordinate axes span exactly
            # the already-derived radical (no assumptions from gate order).
            if len(free)==n-rank_rows(rows):frames.append((piv,free,C,list(linear)))
        if op=='CX':u,v=q;a[v]^=a[u];linear.append((op,u,v))
        elif op=='SWAP':u,v=q;a[u],a[v]=a[v],a[u];linear.append((op,u,v))
    return frames,linear,rows_from_cols(a)


def rank_rows(rows):
    s=Span();return sum(s.add(x) for x in rows)


def basis_variants(a,rows,n,frames):
    degree=[sum(row>>i&1 for row in rows) for i in range(n)]
    orders=[list(range(n)),list(reversed(range(n))),sorted(range(n),key=lambda i:(-degree[i],i)),sorted(range(n),key=lambda i:(degree[i],i))]
    proposals=list(frames)
    for order in orders:
        piv,free,K=radical(rows,n,order);C=[1<<i for i in range(n)]
        for j,k in zip(free,K):C[j]=k
        proposals.append((piv,free,C,None))
    seen=set()
    for piv,free,C,hint in proposals:
        for variant,negative in _aligned_variants(a,n,piv,free,C,rows,hint):
            if negative is not None:yield None,negative;continue
            key=tuple(variant[2])
            if key in seen:continue
            seen.add(key);yield variant,None


def candidate(a,n,piv,free,C,hint=None,*,linear_skeleton=None,skeleton_cols=None,gate_cap=20000):
    b=a.get(0,0);A=[eval_coeff(a,c)^b for c in C];Ai=invert(A);Ci=invert(C);controls=sum(1<<i for i in piv);updates=[];witness=[];ev={i:eval_coeff(a,C[i]) for i in piv}
    for i,j in combinations(piv,2):
        q=_pair(a,C,i,j,ev,b)
        if not q:continue
        w=apply_linear(Ai,q)
        if w&controls:raise ValueError('noninvariant control target')
        updates.extend(('CCX',min(i,j),max(i,j),t) for t in bits(w));witness.append([i,j,w])
    before=linear_gates(Ci);after=linear_gates(A)
    if hint is not None and local.score(n,hint)<local.score(n,before):before=hint
    if skeleton_cols is not None and [apply_linear(skeleton_cols,c) for c in C]==A:
        # A source-derived affine skeleton is another exact linear suffix
        # realization, not a free inverse or a removed gate cost.
        alt=before[::-1]+linear_skeleton
        if local.score(n,alt)<local.score(n,after):after=alt
    after=after+[('X',i) for i in bits(b)];g=before+updates+after
    if len(g)>gate_cap:raise ValueError('candidate gate cap')
    return g,{'input_basis_columns':C,'output_affine_columns':A,'offset':b,'control_positions':piv,'target_positions':free,'nonlinear_updates':witness,'linear_prefix_gates':len(before),'linear_suffix_gates':len(after)}


def materialized_permutation(perm):
    # Selected bit perm[q] holds desired physical output q. Restore with
    # actual SWAPs counted in baseline; no output relabel is free.
    a=list(range(len(perm)));g=[]
    for q,p in enumerate(perm):
        j=a.index(p)
        if j!=q:a[q],a[j]=a[j],a[q];g.append(('SWAP',min(q,j),max(q,j)))
    return g


def baseline(n,g,*,window_budget=16,local_candidate_budget=32):
    from apedp_dyn.vqc_rewrite_verifier import verify_rewrite
    from .reversible_designer_pipeline import compile_circuit
    opts=[('source',g)]
    for name,l in (('r4-local',1),('r3-local',64)):
        r=vp.rewrite(n,g,lookback=l);verify_rewrite(r);opts.append((name,r['selected']+materialized_permutation(r['output_permutation'])))
    r=compile_circuit(n,g,window_budget=window_budget,candidate_budget=local_candidate_budget);opts.append(('r5-window',r['selected']))
    return min(opts,key=lambda x:local.score(n,x[1])),[{'name':name,'metrics':local.metrics(n,x)} for name,x in opts]


def synthesize(n,source,*,term_cap=100000,work_cap=5_000_000,coordinate_budget=12,window_budget=16,local_candidate_budget=32):
    """Exact bounded global synthesis. Source and all contenders independently checked."""
    from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
    if type(coordinate_budget) is not int or not 1<=coordinate_budget<=12:raise ValueError('coordinate budget 1..12')
    g=canonical(n,source)
    try:pol,stats=propagate(n,g,term_cap=term_cap,work_cap=work_cap)
    except SymbolicLimit as e:return {'status':'BOUNDED_STOP','reason':str(e),'n':n,'source_gates':len(g)}
    (base_name,base),opts=baseline(n,g,window_budget=window_budget,local_candidate_budget=local_candidate_budget)
    try:bp,_=propagate(n,base,term_cap=term_cap,work_cap=work_cap)
    except SymbolicLimit:
        # A local rewrite can change intermediate symbolic complexity. The
        # source remains independently certified; record bounded baseline.
        opts.append({'name':'selected-local-baseline','status':'BOUNDED_SYMBOLIC_REPLAY'});base_name,base='source',g;bp=pol
    if bp!=pol:raise ArithmeticError('baseline symbolic mismatch')
    best=base;best_name=base_name;witness=None;attempts=[];a=vector_coefficients(pol);rows=polar_rows(a,n) if stats['degree']<=2 else []
    if stats['degree']<=2:
        frames,skeleton,skeleton_cols=source_frames(n,g,rows)
        for variant,negative in basis_variants(a,rows,n,frames):
            if len(attempts)>=coordinate_budget:break
            if negative is not None:attempts.append({'status':'REJECTED',**negative});continue
            piv,free,C,hint=variant
            try:
                c,w=candidate(a,n,piv,free,C,hint,linear_skeleton=skeleton,skeleton_cols=skeleton_cols);cp,cs=propagate(n,c,term_cap=term_cap,work_cap=work_cap)
                if cp!=pol:raise ArithmeticError('candidate symbolic mismatch')
                m=local.metrics(n,c);b=local.metrics(n,base);eligible=m['ccx']<=b['ccx'] and m['weighted_cost']<b['weighted_cost']
                attempts.append({'status':'EXACT','metrics':m,'control_rank':len(piv),'radical_dimension':len(free),'eligible':eligible,'symbolic_stats':cs})
                if eligible and local.score(n,c)<local.score(n,best):best,best_name,witness=c,'symbolic-radical',w
            except (ValueError,SymbolicLimit) as e:attempts.append({'status':'REJECTED','reason':str(e)})
    else:attempts.append({'status':'REJECTED','reason':'higher-degree global translation radical unsupported; retain exact local baseline'})
    try:cert=verify_symbolic_reversible_synthesis(n,g,best,term_cap=term_cap,work_cap=work_cap)
    except ValueError as e:
        if 'budget exceeded' in str(e):return {'status':'BOUNDED_STOP','reason':'independent verifier: '+str(e),'n':n,'source_gates':len(g)}
        raise
    bm=local.metrics(n,base);sm=local.metrics(n,best);tradeoffs=[k for k in ('gates','depth','ccx') if sm[k]>bm[k]]
    return {'schema':'axiom.symbolic-reversible-designer/v1','status':'IMPROVED' if best_name=='symbolic-radical' else 'BASELINE_RETAINED','n':n,'source':g,'baseline':base,'selected':best,'baseline_kind':base_name,'selected_kind':best_name,'source_metrics':local.metrics(n,g),'baseline_metrics':local.metrics(n,base),'selected_metrics':sm,'selected_tradeoffs':tradeoffs,'symbolic_stats':stats,'degree':stats['degree'],'polar_rows':len(rows),'certificate':cert,'attempts':attempts,'coordinate_witness':witness,'baseline_alternatives':opts,'budgets':{'term_cap':term_cap,'work_cap':work_cap,'coordinate_budget':coordinate_budget,'r5_window_budget':window_budget,'r5_local_candidate_budget':local_candidate_budget},'claim':'exact symbolic coherent permutation equivalence; no ancilla/free relabel; no global optimality'}


def main(argv=None):
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--term-cap',type=int,default=100000);p.add_argument('--work-cap',type=int,default=5_000_000);x=p.parse_args(argv);s=json.loads(x.input.read_text())
    if set(s)!={'n','circuit'}:raise ValueError('input schema')
    r=synthesize(s['n'],s['circuit'],term_cap=x.term_cap,work_cap=x.work_cap);x.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(r['status'],r.get('baseline_metrics'),r.get('selected_metrics'));return 2 if r['status']=='BOUNDED_STOP' else 0

if __name__=='__main__':raise SystemExit(main())
