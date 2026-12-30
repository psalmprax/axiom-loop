"""Re-feed selected charts into direct-output-aware quotient compiler."""
import argparse,dataclasses,json
from pathlib import Path
from collections import Counter
from axiom_loop.geometry.affine_chart import Chart
from axiom_loop.geometry.live_quotient import compile_quotient,Refusal
from axiom_geo_hyperplane_review import check_literal,native
def run(receipts,out,reexpress=False):
    chart_pool={}
    for p in receipts:
        d=json.loads(p.read_text());rows=d.get('rows',d)
        for label,r in rows.items():
            if not r.get('candidate'):continue
            chart_pool.setdefault(label,[]).append((str(p.parent.name),r['chart']))
    result={}
    for label,cs in chart_pool.items():
        attempts=[];best=None
        for parent,c in cs:
            chart=Chart(c['n'],tuple(map(tuple,c['gates'])),tuple(c['outputs']))
            for seed in range(91021,91029):
                for cap in (16,64):
                    try:
                        t,m=compile_quotient(chart,seed,max_products=cap,limit=32,direct_outputs=True,reexpress=reexpress)
                        phase=check_literal(t,m['total_qubits']);counts=Counter(l.split()[0]for l in t.splitlines())
                        key=(m['total_qubits']**2*m['toffoli_like'],m['phase_terms'],counts['CX'])
                        r=dict(parent=parent,seed=seed,cap=cap,q2t=key[0],qubits=m['total_qubits'],ccx=m['toffoli_like'],cx=counts['CX'],phase_terms=m['phase_terms'],counts=m['counts'],status='verified')
                        attempts.append(r)
                        if best is None or key<best[0]:best=(key,t,m,r,dataclasses.asdict(chart));print(label,key,r,flush=True)
                    except Refusal as ex:attempts.append(dict(parent=parent,seed=seed,cap=cap,status='refused',reason=str(ex)))
        if best is None:continue
        _,t,m,r,c=best;(out/f'{label}.kmx').write_text(t)
        rr=native(t,{k:v for k,v in m.items()if k!='ledger'},out/f'{label}.kmb',97132)
        rr['phase_coefficients']=check_literal(t,m['total_qubits']);rr['literal_counts']=dict(Counter(l.split()[0]for l in t.splitlines()))
        result[label]=dict(candidate=r,native=rr,chart=c,ledger=m['ledger'],attempts=attempts)
        (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
        print(label,'actual',rr['total_qubits'],rr['toffoli_like'],rr['depth'],rr['literal_counts'],len(attempts),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('receipts',nargs='+',type=Path);p.add_argument('--reexpress',action='store_true')
    a=p.parse_args();run(a.receipts,a.out,a.reexpress)
