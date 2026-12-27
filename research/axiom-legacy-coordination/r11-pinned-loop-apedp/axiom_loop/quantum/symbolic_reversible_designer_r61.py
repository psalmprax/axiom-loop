"""R6.1: exact vector-monomial fanout synthesis, retaining strongest R6 result.

A reversible linear fanout L maps a pivot basis vector to a target mask.
Conjugating one target toggle by L implements a vector toggle. Group equal
masks and reuse a balanced fanout tree; every physical CX is counted.
"""
from collections import defaultdict
from . import symbolic_reversible_designer as r6,reversible_designer as local


def fanout(n,pivot,targets,*,tree=True,order=None):
    targets=list(targets)
    if pivot not in targets or len(set(targets))!=len(targets) or any(type(i) is not int or not 0<=i<n for i in targets):raise ValueError('fanout target domain')
    rest=[i for i in (sorted(targets) if order is None else order) if i!=pivot]
    if sorted(rest)!=sorted(i for i in targets if i!=pivot):raise ValueError('fanout order')
    if not tree:return [('CX',pivot,t) for t in rest]
    carriers=[pivot];g=[];at=0
    while at<len(rest):
        dst=rest[at:at+len(carriers)]
        g.extend(('CX',c,t) for c,t in zip(carriers,dst));at+=len(dst);carriers.extend(dst)
    return g


def readiness(n,g,ready=None):
    a=[0]*n if ready is None else list(ready)
    for op,*q in g:
        t=max(a[i] for i in q)+1
        for i in q:a[i]=t
    return a


def group_block(n,w,terms,ready):
    targets=list(r6.bits(w))
    if not targets:return []
    if any(w&((1<<i)|(1<<j)) for i,j in terms):raise ValueError('fanout overlaps invariant controls')
    if len(targets)==1:return [('CCX',min(i,j),max(i,j),targets[0]) for i,j in terms]
    # Compare direct vector toggles and various exact L-conjugations. A
    # balanced tree does not copy an unknown quantum state: it is a linear
    # reversible basis transform that is explicitly uncomputed.
    candidates=[[('CCX',min(i,j),max(i,j),t) for i,j in terms for t in targets]]
    pivots=sorted(targets,key=lambda t:(ready[t],t))[:8]
    for pivot in pivots:
        for tree in (True,False):
            for order in (sorted(targets),sorted(targets,key=lambda t:(ready[t],t))):
                L=fanout(n,pivot,targets,tree=tree,order=order)
                middle=[('CCX',min(i,j),max(i,j),pivot) for i,j in terms]
                candidates.append(L[::-1]+middle+L)
    return min(candidates,key=lambda g:(local.metrics(n,g)['weighted_cost'],max(readiness(n,g,ready)),len(g),local.metrics(n,g)['depth']))


def grouped_updates(n,witness,prefix,*,heavy_first=True):
    groups=defaultdict(list)
    for i,j,w in witness['nonlinear_updates']:
        if w:groups[w].append((i,j))
    items=list(groups.items())
    if heavy_first:items.sort(key=lambda z:(-len(z[1])*z[0].bit_count(),-len(z[1]),z[0]))
    else:items.sort(key=lambda z:z[0])
    ready=readiness(n,prefix);out=[]
    for w,terms in items:
        terms=sorted(terms,key=lambda ij:(max(ready[ij[0]],ready[ij[1]]),ij));g=group_block(n,w,terms,ready);out.extend(g);ready=readiness(n,g,ready)
    return out,{'vector_groups':len(items),'shared_group_terms':sum(len(v)-1 for _,v in items),'max_target_vector_weight':max((w.bit_count() for w,_ in items),default=0),'direct_ccx_count':sum(w.bit_count()*len(v) for w,v in items),'fanout_ccx_count':sum(g[0]=='CCX' for g in out)}


def synthesize(n,source,*,term_cap=100000,work_cap=5_000_000,coordinate_budget=12,window_budget=16,local_candidate_budget=32):
    from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
    prior=r6.synthesize(n,source,term_cap=term_cap,work_cap=work_cap,coordinate_budget=coordinate_budget,window_budget=window_budget,local_candidate_budget=local_candidate_budget)
    if prior['status']=='BOUNDED_STOP':return prior
    g=prior['source'];pol,stats=r6.propagate(n,g,term_cap=term_cap,work_cap=work_cap);a=r6.vector_coefficients(pol);base=prior['selected'];best=base;best_w=None;best_stats=None;attempts=[]
    if stats['degree']<=2:
        rows=r6.polar_rows(a,n);frames,skeleton,sc=r6.source_frames(n,g,rows)
        variants=r6.basis_variants(a,rows,n,frames)
        count=0
        for variant,negative in variants:
            if count>=coordinate_budget:break
            count+=1
            if negative is not None:attempts.append({'status':'REJECTED',**negative});continue
            piv,free,C,hint=variant
            try:
                direct,w=r6.candidate(a,n,piv,free,C,hint,linear_skeleton=skeleton,skeleton_cols=sc);k=w['linear_prefix_gates'];l=w['linear_suffix_gates'];prefix=direct[:k];suffix=direct[len(direct)-l:] if l else []
                for order in (True,False):
                    update,st=grouped_updates(n,w,prefix,heavy_first=order);c=prefix+update+suffix
                    if len(c)>20000:raise ValueError('candidate gate cap')
                    cp,cs=r6.propagate(n,c,term_cap=term_cap,work_cap=work_cap)
                    if cp!=pol:raise ArithmeticError('vector fanout symbolic mismatch')
                    m=local.metrics(n,c);b=local.metrics(n,base);eligible=m['ccx']<=b['ccx'] and m['weighted_cost']<b['weighted_cost'];attempts.append({'status':'EXACT','metrics':m,'fanout_stats':st,'symbolic_stats':cs,'eligible':eligible,'heavy_first':order})
                    if eligible and local.score(n,c)<local.score(n,best):best,best_w,best_stats=c,w,st
            except (ValueError,r6.SymbolicLimit) as e:attempts.append({'status':'REJECTED','reason':str(e)})
    else:attempts.append({'status':'REJECTED','reason':'higher-degree global translation radical unsupported; retain R6'})
    try:certificate=verify_symbolic_reversible_synthesis(n,g,best,term_cap=term_cap,work_cap=work_cap)
    except ValueError as e:
        if 'budget exceeded' in str(e):return {'status':'BOUNDED_STOP','reason':'independent verifier: '+str(e),'n':n,'source_gates':len(g)}
        raise
    bm=local.metrics(n,base);sm=local.metrics(n,best)
    return {'schema':'axiom.symbolic-reversible-designer-r61/v1','status':'IMPROVED' if best_w is not None else 'BASELINE_RETAINED','n':n,'source':g,'baseline':base,'selected':best,'baseline_kind':'r6-strongest','selected_kind':'vector-fanout' if best_w is not None else 'r6-strongest','source_metrics':prior['source_metrics'],'baseline_metrics':bm,'selected_metrics':sm,'selected_tradeoffs':[k for k in ('gates','depth','ccx') if sm[k]>bm[k]],'r6_underlying_baseline_metrics':prior['baseline_metrics'],'r6_selected_kind':prior['selected_kind'],'degree':stats['degree'],'symbolic_stats':stats,'fanout_stats':best_stats,'coordinate_witness':best_w,'attempts':attempts,'certificate':certificate,'budgets':prior['budgets'],'claim':'exact vector-valued monomial conjugation; full coherent phase-free equivalence; no free ancillas or output relabel'}


def main(argv=None):
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);x=p.parse_args(argv);s=json.loads(x.input.read_text())
    if set(s)!={'n','circuit'}:raise ValueError('input schema')
    r=synthesize(s['n'],s['circuit']);x.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(r['status'],r.get('baseline_metrics'),r.get('selected_metrics'));return 2 if r['status']=='BOUNDED_STOP' else 0

if __name__=='__main__':raise SystemExit(main())
