import argparse,dataclasses,json
from pathlib import Path
from collections import Counter
from axiom_loop.geometry.affine_chart import Chart
from axiom_loop.geometry.live_quotient import compile_quotient,Refusal
from axiom_geo_hyperplane_review import check_literal,native
def run(source,out):
    d=json.loads(source.read_text());rows={}
    for label in ('baseline20','hyperplanes-prefer'):
        r=d['rows'][label];c=r['chart'];chart=Chart(c['n'],tuple(map(tuple,c['gates'])),tuple(c['outputs']))
        attempts=[];best=None
        for stage in range(len(chart.gates)+1):
            relax=()if not stage else(stage,)
            for seed in (91021,91022,91023,91024):
                try:
                    t,m=compile_quotient(chart,seed,max_products=64,limit=32,relax_stages=relax)
                    phase=check_literal(t,m['total_qubits']);counts=Counter(l.split()[0]for l in t.splitlines())
                    obj=(m['total_qubits']**2*m['toffoli_like'],m['phase_terms'],counts['CX'])
                    v=dict(stage=stage,seed=seed,q2t=obj[0],qubits=m['total_qubits'],ccx=m['toffoli_like'],cx=counts['CX'],phase_terms=m['phase_terms'],counts=m['counts'],status='verified')
                    attempts.append(v)
                    if best is None or obj<best[0]:best=(obj,t,m,v);print(label,obj,v,flush=True)
                except Refusal as e:attempts.append(dict(stage=stage,seed=seed,status='refused',reason=str(e)))
        if best:
            _,t,m,v=best;(out/f'{label}.kmx').write_text(t)
            rr=native(t,{k:x for k,x in m.items()if k!='ledger'},out/f'{label}.kmb',97132)
            rr['phase_coefficients']=check_literal(t,m['total_qubits']);rr['literal_counts']=dict(Counter(l.split()[0]for l in t.splitlines()))
            rows[label]=dict(candidate=v,native=rr,chart=dataclasses.asdict(chart),ledger=m['ledger'],attempts=attempts)
        else:rows[label]=dict(candidate=None,attempts=attempts)
        (out/'receipt.json').write_text(json.dumps(rows,indent=2)+'\n')
        print(label,'done',len(attempts),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();run(a.source,a.out)
