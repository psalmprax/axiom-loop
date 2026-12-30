"""Re-feed exact low-frontier network into the measured quotient compiler."""
import argparse,dataclasses,json,time
from pathlib import Path
from collections import Counter
from axiom_loop.geometry.charts import Certificate
from axiom_loop.geometry.affine_chart import Chart,optimize_joint
from axiom_loop.geometry.frontier_order import solve
from axiom_loop.geometry.live_quotient import compile_quotient,Refusal
from axiom_geo_hyperplane_review import check_literal,native
def run(guided,out):
    d=json.loads(guided.read_text());rows={}
    for g in d['charts']:
        label='guide'+str(g['guide']);n=g['best']
        base=Chart.from_certificate(Certificate(6,tuple(map(tuple,n['gates'])),tuple(n['output_masks'])))
        attempts=[];best=None
        variants=[('original',base)]
        for seed in range(94001,94005):
            v,info=solve(base,seed);variants.append((f'order-{seed}',v))
            r,_=optimize_joint(v,seed=seed,sweeps=6,random_masks=32);variants.append((f'gauge-{seed}',r))
        for name,chart in variants:
            for seed in (91021,91022,91023,91024):
                for cap,ov in ((16,True),(64,True),(64,False)):
                    spec=dict(variant=name,seed=seed,cap=cap,overwrite=ov)
                    try:
                        t,m=compile_quotient(chart,seed,max_products=cap,limit=32,overwrite=ov,direct_outputs=False)
                        phases=check_literal(t,m['total_qubits'])
                        counts=Counter(l.split()[0]for l in t.splitlines());q2t=m['total_qubits']**2*m['toffoli_like']
                        rec=dict(**spec,q2t=q2t,qubits=m['total_qubits'],ccx=m['toffoli_like'],phase_terms=m['phase_terms'],cx=counts['CX'],phase_coefficients=phases,counts=m['counts'],status='verified')
                        attempts.append(rec);key=(q2t,m['phase_terms'],counts['CX'])
                        if best is None or key<best[0]:
                            best=(key,t,m,rec,dataclasses.asdict(chart))
                            print(label,key,rec,flush=True)
                    except Refusal as ex:attempts.append(dict(**spec,status='refused',reason=str(ex)))
        if best is None:rows[label]={'candidate':None,'attempts':attempts};continue
        _,text,meta,rec,c=best
        (out/f'{label}.kmx').write_text(text)
        r=native(text,{k:v for k,v in meta.items()if k!='ledger'},out/f'{label}.kmb',97132)
        r['literal_counts']=dict(Counter(l.split()[0]for l in text.splitlines()))
        r['phase_coefficients']=check_literal(text,meta['total_qubits'])
        rows[label]=dict(candidate=rec,native=r,chart=c,ledger=meta['ledger'],attempts=attempts)
        (out/'receipt.json').write_text(json.dumps(rows,indent=2)+'\n')
        print(label,'actual',r['total_qubits'],r['toffoli_like'],r['depth'],r['literal_counts'],len(attempts),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('guided',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();run(a.guided,a.out)
