"""Choose exact same-interface nonoverlapping block variants by static
Toffoli then operation count. The independent re-splicer authenticates
every selected block against the pinned source; raw count is not score.
"""
def choose(parent,candidate):
    out={};sources={}
    for label,rows in [('parent',parent),('tower',candidate)]:
        for x in rows:
            if 'replacement' not in x or (label=='parent' and not x.get('accepted')):continue
            k=(x['start'],x['end']);source_cost=x.get('source_ccx',x.get('source_costed'))
            if k in sources and sources[k]!=source_cost:raise ValueError('source cost mismatch')
            sources[k]=source_cost
            ops=x['replacement'];cost=sum(o in (48,49,50) for o,_ in ops);n=len(ops)
            if cost>source_cost or n>=x['source_ops']:continue
            rank=(cost,n)
            if k not in out or rank<out[k][0]:out[k]=(rank,{**x,'accepted':True,'source_ccx':source_cost,'resynth_ops':n,'variant':label})
    r=[a[1] for _,a in sorted(out.items())]
    if any(x['end']>y['start'] for x,y in zip(r,r[1:])):raise ValueError('overlapping intervals')
    return {'regions':r,'static_ops_saved':sum(x['source_ops']-x['resynth_ops'] for x in r),'toffoli_saved':sum(x['source_ccx']-sum(o in (48,49,50) for o,_ in x['replacement']) for x in r),'competition_promotion':False}
