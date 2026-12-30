"""Re-feed every distinct guided rank-eight candidate, no cherry-picking."""
import argparse,dataclasses,json
from pathlib import Path
from collections import Counter
from axiom_loop.geometry.charts import Certificate
from axiom_loop.geometry.affine_chart import Chart
from axiom_loop.geometry.frontier_order import solve
from axiom_loop.geometry.live_quotient import compile_quotient,Refusal
from axiom_geo_hyperplane_review import check_literal,native
def run(source,out):
    d=json.loads(source.read_text());seen=set();rows=[];best=None
    for g in d['charts']:
        for entry in g.get('low_frontier',[]):
            n=entry['network'];key=json.dumps(n,sort_keys=True)
            if key in seen:continue
            seen.add(key);c=Chart.from_certificate(Certificate(6,tuple(map(tuple,n['gates'])),tuple(n['output_masks'])))
            for seed in (91021,91022,91023):
                order,info=solve(c,seed=seed)
                for name,chart in [('ordered',order),('original',c)]:
                    spec=dict(guide=g['guide'],trial=entry['trial'],seed=seed,variant=name)
                    try:
                        t,m=compile_quotient(chart,seed,max_products=64,limit=32,direct_outputs=True)
                        phase=check_literal(t,m['total_qubits']);counts=Counter(l.split()[0]for l in t.splitlines())
                        q2t=m['total_qubits']**2*m['toffoli_like'];r=dict(**spec,q2t=q2t,qubits=m['total_qubits'],ccx=m['toffoli_like'],cx=counts['CX'],phase_terms=m['phase_terms'],counts=m['counts'],status='verified')
                        rows.append(r);obj=(q2t,m['phase_terms'],counts['CX'])
                        if best is None or obj<best[0]:
                            best=(obj,t,m,r,dataclasses.asdict(chart))
                            print('best',obj,r,flush=True)
                            (out/'best.kmx').write_text(t)
                            rr=native(t,{k:v for k,v in m.items()if k!='ledger'},out/'best.kmb',97132)
                            rr['phase_coefficients']=phase;rr['literal_counts']=dict(counts)
                            (out/'best.json').write_text(json.dumps(dict(candidate=r,native=rr,chart=dataclasses.asdict(chart),ledger=m['ledger']),indent=2)+'\n')
                    except Refusal as ex:rows.append(dict(**spec,status='refused',reason=str(ex)))
            (out/'attempts.json').write_text(json.dumps(dict(unique_charts=len(seen),attempts=rows),indent=2)+'\n')
    print('done',len(seen),len(rows),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();run(a.source,a.out)
