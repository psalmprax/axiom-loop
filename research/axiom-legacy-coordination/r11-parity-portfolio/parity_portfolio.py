"""Cost-bearing GF(2) output parity basis for exact reversible portfolio.

Every row addition is an actual CX in the coordinate map and another in
its inverse. All accepted circuits are independently proved by APEDP.
"""
from collections import defaultdict
from itertools import combinations
import hashlib,json,time
from axiom_loop.quantum import symbolic_reversible_designer as r6,symbolic_reversible_designer_r61 as r61,reversible_designer as local
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis

def digest(x):return hashlib.sha256(json.dumps(x,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def parity_steps(n,terms,target_positions,cap=64):
    pairs=sorted({tuple(sorted((i,j))) for i,j,w in terms}); pi={p:k for k,p in enumerate(pairs)}
    rows={t:0 for t in target_positions};positions=set(rows)
    for i,j,w in terms:
        if i in positions or j in positions or i==j:raise ValueError('control-target overlap')
        for t in r6.bits(w):
            if t not in rows:raise ValueError('outside target subspace')
            rows[t]^=1<<pi[tuple(sorted((i,j))) ]
    transform=[];initial=sum(x.bit_count() for x in rows.values());trajectory=[]
    for _ in range(cap):
        active=[t for t in rows if rows[t]]
        # Δ = 7*(old CCX–new CCX)–2 (basis and inverse CX).
        options=[]
        for u in active:
            for v in active:
                if u==v:continue
                w=rows[v]^rows[u];saving=rows[v].bit_count()-w.bit_count()
                if saving:options.append((7*saving-2,u,v,w))
        if not options:break
        gain,u,v,w=max(options,key=lambda z:(z[0],-z[1],-z[2]))
        if gain<=0:break
        rows[v]=w;transform.append(('CX',u,v));trajectory.append(gain)
    middle=[('CCX',*pairs[k],t) for t,row in rows.items() for k in r6.bits(row)]
    return transform,middle,{'initial_ccx':initial,'transformed_ccx':len(middle),'shears':len(transform),'local_weighted_saving':sum(trajectory),'gain_trace':trajectory}

def ccx_blocks(g):
    """Maximal consecutive CCX segments with disjoint controls/targets."""
    start=0;cs=set();ts=set()
    for k,(op,*q) in enumerate(g):
        legal=op=='CCX' and not ({q[0],q[1]}&ts or q[2] in cs)
        if not legal:
            if k>start:yield start,k
            start=k;cs=set();ts=set()
        if op=='CCX':cs.update(q[:2]);ts.add(q[2])
        else:start=k+1
    if len(g)>start:yield start,len(g)

def local_blocks(n,g):
    out=[];at=0;stats=[]
    for i,j in ccx_blocks(g):
        w=defaultdict(int);targets=set()
        for _,a,b,c in g[i:j]:w[tuple(sorted((a,b)))]^=1<<c;targets.add(c)
        f,m,s=parity_steps(n,[(a,b,v) for (a,b),v in sorted(w.items())],sorted(targets));new=f+m+f[::-1]
        if local.score(n,new)<local.score(n,g[i:j]):out.extend(g[at:i]);out.extend(new);at=j;stats.append({'start':i,'end':j,**s})
    return out+g[at:],stats

def compile_portfolio(n,source,incumbent=None,*,coordinate_budget=12,shear_cap=64,base_budgets=None,term_cap=100000,work_cap=5_000_000):
    if not 1<=coordinate_budget<=12 or not 1<=shear_cap<=128:raise ValueError('budget')
    start=time.perf_counter();g=r6.canonical(n,source);arms=[];candidate=incumbent
    try:terms,stats=r6.propagate(n,g,term_cap=term_cap,work_cap=work_cap)
    except r6.SymbolicLimit as e:return {'status':'BOUNDED_STOP','reason':str(e),'n':n}
    if candidate is None:
        prior=r61.synthesize(n,g,**(base_budgets or {}))
        if prior['status']=='BOUNDED_STOP':return prior
        candidate=prior['selected']
    base=r6.canonical(n,candidate);baseproof=verify_symbolic_reversible_synthesis(n,g,base,term_cap=term_cap,work_cap=work_cap);bm=local.metrics(n,base);base_time=time.perf_counter()-start
    best=base;kind='archived-or-live-portfolio';bestproof=baseproof
    def admit(name,c,details):
        nonlocal best,kind,bestproof
        m=local.metrics(n,c);eligible=m['ccx']<=bm['ccx'] and m['weighted_cost']<bm['weighted_cost'];row={'arm':name,'metrics':m,'eligible':eligible,'details':details}
        if eligible and local.score(n,c)<local.score(n,best):
            try:proof=verify_symbolic_reversible_synthesis(n,g,c,term_cap=term_cap,work_cap=work_cap)
            except ValueError as e:
                if 'budget' not in str(e):raise
                row['proof_status']='BOUNDED_STOP';arms.append(row);return
            row['proof_status']=proof['status'];best,kind,bestproof=c,name,proof
        arms.append(row)
    for label,c in [('source',g),('incumbent',base)]:
        c,s=local_blocks(n,c);admit('local-'+label,c,s)
    if stats['degree']<=2:
        a=r6.vector_coefficients(terms);rows=r6.polar_rows(a,n);frames,skeleton,sc=r6.source_frames(n,g,rows)
        for k,(variant,negative) in enumerate(r6.basis_variants(a,rows,n,frames)):
            if k>=coordinate_budget:break
            if negative is not None:arms.append({'arm':'coordinate','rejected':negative});continue
            p,f,C,h=variant
            try:
                direct,w=r6.candidate(a,n,p,f,C,h,linear_skeleton=skeleton,skeleton_cols=sc);j=w['linear_prefix_gates'];l=w['linear_suffix_gates'];prefix=direct[:j];suffix=direct[-l:] if l else []
                b,m,s=parity_steps(n,w['nonlinear_updates'],f,shear_cap);c=prefix+b+m+b[::-1]+suffix
                # Also combine coordinate basis into neighbouring affine
                # circuits through actual gate reduction; no free basis map.
                admit('global-parity',c,{'coordinate':k,**s})
                opt=r6.vp.rewrite(n,c,lookback=64);from apedp_dyn.vqc_rewrite_verifier import verify_rewrite
                verify_rewrite(opt);c2=opt['selected']+r6.materialized_permutation(opt['output_permutation']);admit('global-parity+rewrite',c2,{'coordinate':k,**s})
            except (ValueError,r6.SymbolicLimit) as e:arms.append({'arm':'coordinate','rejected':str(e)})
    else:arms.append({'arm':'global-parity','rejected':'degree>2; local route only'})
    return {'status':'IMPROVED' if best!=base else 'RETAINED','n':n,'selected':best,'baseline':base,'selected_kind':kind,'baseline_metrics':bm,'selected_metrics':local.metrics(n,best),'source_metrics':local.metrics(n,g),'certificate':bestproof,'attempts':arms,'base_s':base_time,'total_s':time.perf_counter()-start,'degree':stats['degree']}

if __name__=='__main__':
 import argparse
 from pathlib import Path
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args();d=json.loads(a.input.read_text());r=compile_portfolio(d['n'],d['circuit'],d.get('incumbent'));a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(r['status']);raise SystemExit(2 if r['status']=='BOUNDED_STOP' else 0)
