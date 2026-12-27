"""Exploratory reproducible problem-first compiler benchmark (no holdouts)."""
import argparse,json,random,time,hashlib
from pathlib import Path
from axiom_loop.research.omega_qdc import compile_problem,openqasm3,SCHEMA
from apedp_dyn.omega_qdc_certificate import verify_receipt
from scientia_x.omega_field_isotopy import discover
from axiom_gtc.omega_tensor_roadmap import alternate_tower_terms
from axiom_gtc.omega_dataflow_frames import compile_shared

def tables(n,k,f):
    out=[0]*k
    for x in range(1<<n):
        y=f(x)
        for j in range(k):
            if y>>j&1:out[j]|=1<<x
    return out

def make_panel():
    rng=random.Random(582791);out=[]
    for j in range(12):
        n=6;ps=[]
        common=[(1<<i)|(1<<l) for i in range(3) for l in range(3,6)]
        for _ in range(4):ps.append(rng.sample(common,rng.randint(3,7)))
        out.append((f'quadratic-{j}',{'schema':SCHEMA,'mode':'xor','inputs':n,'tables':tables(n,4,lambda x:sum((sum((x&m)==m for m in p)%2)<<i for i,p in enumerate(ps)))}))
    for j in range(12):
        n=6;ps=[]
        common=[(1<<i)|(1<<l)|(1<<m) for i in range(2) for l in range(2,4) for m in range(4,6)]
        for _ in range(3):ps.append(rng.sample(common,rng.randint(4,8)))
        out.append((f'cubic-{j}',{'schema':SCHEMA,'mode':'xor','inputs':n,'tables':tables(n,3,lambda x:sum((sum((x&m)==m for m in p)%2)<<i for i,p in enumerate(ps)))}))
    for k in (2,3,4):
        mask=(1<<k)-1;n=2*k
        for name,f in [('add',lambda x:(x&mask)+(x>>k)),('mult',lambda x:(x&mask)*(x>>k)),
                       ('compare',lambda x:int((x&mask)<(x>>k))),('xor',lambda x:(x&mask)^(x>>k))]:
            out.append((f'{name}-{k}',{'schema':SCHEMA,'mode':'xor','inputs':n,'tables':tables(n,1 if name=='compare' else 2*k if name=='mult' else k+1 if name=='add' else k,f)}))
    for i in range(8):
        n=5+i%2;out.append((f'random-{i}',{'schema':SCHEMA,'mode':'xor','inputs':n,'tables':[rng.getrandbits(1<<n) for _ in range(3)]}))
    for i in range(8):
        n=4+i%3;out.append((f'phase-{i}',{'schema':SCHEMA,'mode':'phase','inputs':n,'tables':[rng.getrandbits(1<<n)]}))
    return out

def compact(r):
    return {'problem_sha256':r['problem_sha256'],'problem':r['problem'],'objective':r['objective'],'topology':r['topology'],
            'status':r['status'],'selected':r.get('selected'),'baseline':r['baseline'],'feasible_baseline':r['feasible_baseline'],
            'ledger':r['ledger'],'pareto':r.get('pareto',[]),'bounds':r['bounds'],'schema':r['schema']}

def main(models,out,example):
    rows=[];panel=make_panel()
    for name,p in panel:
        t=time.perf_counter();r=compile_problem(p,orders=4,seed=139)
        verify_receipt(r)
        # Compare under the same scratch budget as direct ANF, including
        # any stronger zero-width sharing or rank route available to QDC.
        w=r['baseline']['width'];s=compile_problem(p,orders=4,seed=139,max_width=w)
        verify_receipt(s)
        z=compile_problem(p,orders=4,seed=139,max_width=p['inputs']+(0 if p['mode']=='phase' else len(p['tables'])))
        if z['status']=='CERTIFIED':verify_receipt(z)
        rows.append({'name':name,'unrestricted':compact(r),'fixed_width':compact(s),'zero_scratch':compact(z),'elapsed_s':time.perf_counter()-t})
        if len(rows)%10==0:print('Boolean',len(rows),'/',len(panel),flush=True)
    actual=[];models_data=json.loads(models.read_text())
    for n in (12,24):
        row=next(x for x in models_data if len(x['model']['tensor'])==n);T=row['model']['tensor'];c=discover(T)
        options=[compile_shared(n,n,alternate_tower_terms(c,chart=chart),policy='original',seed=4813) for chart in ('infinity','shifted_infinity')]
        inc=min(options,key=len);p={'schema':SCHEMA,'mode':'bilinear','tensor':T,'rows':[1<<i for i in range(n)]}
        r=compile_problem(p,source={'width':3*n,'gates':inc},seed=4813,max_width=3*n)
        verify_receipt(r);actual.append({'name':f'actual-DQI-GF{n}','original_region_start':row['start'],'source_models_sha256':hashlib.sha256(models.read_bytes()).hexdigest(),'result':compact(r)})
        print('actual tensor',n,r['selected']['resources'],flush=True)
    routed=[]
    for name,p in [panel[0],panel[12],panel[24],panel[36]]:
        for topo in ('line','grid'):
            r=compile_problem(p,topology=topo,orders=2,seed=139)
            verify_receipt(r)
            alt=compile_problem(p,topology=topo,orders=2,seed=139,objective=('gates','toffoli_like','width','depth'))
            verify_receipt(alt);routed.append({'name':name,'result':compact(r),'gate_first':compact(alt)})
    out.write_text(json.dumps({'scope':'exploratory exact local circuits, not full DQI or physical device','rows':rows,'actual':actual,'routed':routed},separators=(',',':'))+'\n')
    r=rows[0]['fixed_width'];example.write_text(openqasm3(r['selected']))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('models','out','example'):p.add_argument(name,type=Path)
    a=p.parse_args();main(a.models,a.out,a.example)
