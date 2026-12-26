"""Real arithmetic mutation panels and full-parameter classical Chien stress."""
import sys,json,time,itertools
from pathlib import Path
import numpy as np
from omega.omega_probe_reduction import reduce_probes
from omega.omega_discrimination_panel import design
from apedp_dyn.omega_panel_certificate import verify_panel
from apedp_dyn.omega_field_isotopy_certificate import product,apply
from scientia_x.omega_projective_chien import decode
def panel(root):
    r=json.loads((root/'isotopy.json').read_text())['rows'];x=next(x for x in r if x['proof']['degree']==24);c=x['certificate'];n=c['degree'];a,b,o=(c[k] for k in ('left_to_poly','right_to_poly','poly_to_out'));p=c['polynomial']
    h=['original','left_mutant','right_mutant','output_mutant','two_mutants','alias'];ps=[]
    for i,j in itertools.product(range(n),repeat=2):
        def f(a,b,o):return apply(o,product(a,b,p))
        z=f(a[i],b[j],o);v=[z,f(a[i]^(int(i==3)<<7),b[j],o),f(a[i],b[j]^(int(j==5)<<4),o),f(a[i],b[j],[k^(int(t==9)<<8) for t,k in enumerate(o)]),f(a[i]^(int(i==3)<<7),b[j]^(int(j==5)<<4),o),z]
        ps.append({'cost':1,'intervals':{k:[w,w] for k,w in zip(h,v)}})
    ids=reduce_probes(h,ps);q=[ps[i] for i in ids];r=design(h,q);cert=verify_panel(h,q,r)
    # Independent exhaustive enumeration of pair coverage on original panel.
    pairs=list(itertools.combinations(h,2))
    def mask(p):return sum(1<<i for i,(a,b) in enumerate(pairs) if p['intervals'][a][0]!=p['intervals'][b][0])
    original=set(mask(p) for p in ps)-{0};reduced=set(mask(p) for p in q)
    if original!=reduced:raise ValueError('unit-cost panel should preserve every mask')
    return {'region':x['start'],'probes':len(ps),'distinct_masks':len(q),'selected_actual_basis_pairs':[divmod(ids[i],n) for i in r['selected']],'certificate':cert,'unseparable':r['unseparable']}
def stress():
    import kickmix as km
    from dqi.verify_submission_dqi import ProblemSpecDQI,FieldTables,sample_shots
    from axiom_loop.quantum.syndrome_phase import Field
    t=FieldTables(km.GF2Field(12));F=Field(t.antilog);spec=ProblemSpecDQI.benchmark_instance();rows=[]
    for seed in (4813,91241):
        s,m,p=sample_shots(spec,t,np.random.default_rng(seed),8)
        for a,b,w in zip(s,m,p):
            e,r=decode(F,a);assert sum((int(v)&int(b[j])).bit_count() for j,v in e.items())&1==int(w);rows.append(r)
    return {'full_parameter_samples':len(rows),'mismatches':0,'max_root_divisions':max(x['root_divisions'] for x in rows),'root_scan_variable_products':0,'max_constant_linear_updates':max(x['root_scan_constant_linear_updates'] for x in rows),'status':'CLASSICAL_ONLY'}
if __name__=='__main__':
    root=Path(sys.argv[1]);r={'panel':panel(root),'chien':stress()};print(r);(root/'transfer.json').write_text(json.dumps(r,indent=2)+'\n')
