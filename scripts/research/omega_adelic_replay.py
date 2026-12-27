"""Recompute finite selected certificates, not timings. Optional actual DQI replay."""
import argparse,gzip,json
from pathlib import Path
from apedp_dyn.omega_adelic_arithmetic import *
from apedp_dyn.omega_adelic_trace import verify as trace
from apedp_dyn.omega_qdc_symbolic import verify_symbolic
from apedp_dyn.omega_qdc_angle import verify_rz
from apedp_dyn.omega_qdc_decode import verify_decoder
from apedp_dyn.omega_qdc_fault_execution import scalar,fault_ambiguity
def same(a,b):
    if digest(json.loads(json.dumps(a)))!=digest(json.loads(json.dumps(b))):raise ValueError('replay mismatch')
def read(root,name):
    with gzip.open(root/('adelic-r1-'+name+'.json.gz'),'rt') as f:return json.load(f)
def replay(root):
    count={};a=read(root,'arithmetic')
    for n,b,p,c in a['places']:same(check_places(n,b,{int(k):v for k,v in p.items()}),c)
    for m,c in a['flags']:same(lattice_flag(m,c['primes']),c)
    for x,y,p,op,z,c in a['witt']:same(verify_witt(x,y,p,op,z),c)
    for T,A,p,k,c,actual in a['rank']:
        same(rank_obstruction(T,A,p,k),c);same(rank_q(T),actual)
    for r,c in a['squaring']:same(verify_square_chain(r),c)
    for r in a['fused']:
        same(verify_frobenius_multiply(r['arithmetic']),r['basis_certificate'])
        for key,ck in [('gates','certificate'),('baseline','baseline_certificate')]:same(verify_symbolic(r['problem'],36,r[key]),r[ck])
    for n,terms,r,c in a['definitions']:same(verify_definition(n,terms,r['terms']),c)
    for r,c in a['dynamics']:same(verify_dynamics(r,c['primes']),c)
    for old,r,c in a['short_bases']:same(verify_short_basis(old,r),c)
    count.update({k:len(v) for k,v in a.items()})
    rows=read(root,'trace')
    for r in rows:
        c=r['certificate'];same(trace(r['n'],r['source'],r['candidate'],c['order']),c)
    count['trace']=len(rows)
    rows=read(root,'support')
    for row in rows:
        r=row['receipt'];same(verify_support(r['polynomial'],r['syndrome'],r['t'],r['result']),r['certificate'])
        same(sorted(row['reference']),sorted(r['result']['support']))
        m=dict(row['support_masks']);same(sum((m[x]&v).bit_count() for x,v in row['reference'])%2,row['phase'])
    count['support']=len(rows)
    rows=read(root,'angles')
    for r in rows: s=r['selected'];same(verify_rz(*r['angle'],s['gates']),s['certificate'])
    count['angles']=len(rows)
    codes=read(root,'codes');count['codes']=0
    for r in codes['rows']:
        for k in ('baseline','graph'):
            s=r[k];same(verify_decoder(r['n'],s['checks'],s['lx'],s['lz'],codes['channel_IXZY'],exhaustive=True),s['certificate']);count['codes']+=1
    count['fault_patterns']=0
    for r in read(root,'hardware')['rows']:
        g=r['gates'];n=r['n'];s=next(x for x in codes['rows'] if x['n']==n)[r['arm']]
        loc=[(j,q,k) for j,(op,*qs) in enumerate(g) if op!='MEASURE' for q in qs for k in (1,2,3)];z=[scalar(n,g,*l) for l in loc];same(z,r['exact_fault_rows'])
        same(fault_ambiguity(n,s['checks'],s['lx'],s['lz'],z,True),r['with_ideal_final_syndrome'])
        same(fault_ambiguity(n,s['checks'],s['lx'],s['lz'],z,False),r['observed_only']);count['fault_patterns']+=len(z)
    count['rsi_selected']=0
    for row in read(root,'rsi')['rows']:
        for arm in row['arms'].values():
            for r in arm['rows']+arm['training']:
                s=r['selected'];same(verify_symbolic(r['problem'],s['width'],s['gates']),s['certificate']);count['rsi_selected']+=1
    from omega_adelic_source_model import check
    models=read(root,'source-model')
    for t,s,p,r in models['base_field_models']+[models['extension_counterexample']]:same(check(t,s,p),r)
    count['frobenius_rank_models']=len(models['base_field_models'])
    count['frobenius_counterexamples']=1
    return count
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);p.add_argument('--dqi-source',type=Path);p.add_argument('--lifetimes',type=Path);a=p.parse_args()
    res=replay(a.evidence)
    if a.dqi_source and a.lifetimes:
        from omega_adelic_dqi import run,sha
        d=read(a.evidence,'dqi')
        if sha(a.dqi_source)!=d['source_sha256'] or sha(a.lifetimes)!=d['lifetimes_sha256']:raise ValueError('source binding')
        for r in d['rows']:same(run(a.dqi_source,a.lifetimes,r['witness']),r)
        res['dqi_windows']=len(d['rows'])
    print(json.dumps(res,indent=2))
