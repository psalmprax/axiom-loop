"""Fresh matched chart portfolio, exact phase proof and original KMB replay."""
import argparse, dataclasses, hashlib,json,random,time
from collections import Counter
from pathlib import Path
from axiom_loop.geometry.charts import Certificate
from axiom_loop.geometry.affine_chart import Chart,rebase,optimize_joint
from axiom_loop.geometry.live_quotient import compile_quotient,Refusal
from axiom_loop.geometry.frontier_order import solve as order_solve
from axiom_geo_hyperplane_review import parse,native,check_literal

def variants(e,label,row,source,ordered=False):
    c=row['chart'];rebased=Chart(c['n'],tuple(map(tuple,c['gates'])),tuple(c['outputs']))
    if label=='baseline20':base=Chart.from_certificate(parse(source))
    else:
        d=json.loads((e/(label+'.json')).read_text())['final']
        base=Chart.from_certificate(Certificate(6,tuple(map(tuple,d['gates'])),tuple(d['output_masks'])))
    if ordered:
        for name,c in (("original",base),("joint",rebased)):
            for seed in (91071,91072,91073,91074):
                v,order=order_solve(c,seed=seed)
                yield f"{name}-ordered-{seed}",v
        return
    yield "original",base;yield "joint",rebased
    # Fresh triangular gauges; identical seeds/trials per chart.
    for seed in range(92001,92005):
        v,_=optimize_joint(base,seed=seed,sweeps=6,random_masks=32)
        yield f"gauge-{seed}",v

def run(source,e,out,quick=False,ordered=False,final_only=False,legacy_alignment=False):
    old=json.loads((e/'joint-review/joint-review.json').read_text())
    rows={};start=time.monotonic()
    for label,row in old.items():
        attempts=[];best=None;pareto=[]
        for name,chart in variants(e,label,row,source,ordered):
            for seed in (91021,91022,91023,91024):
                for cap,ov in ((16,True),(64,True),(64,False)):
                    if quick and seed not in (91021,91022):continue
                    spec=dict(variant=name,seed=seed,cap=cap,overwrite=ov,guard_intermediate=not final_only,direct_outputs=False,joint_phase=not legacy_alignment)
                    try:
                        t,d=compile_quotient(chart,seed,max_products=cap,limit=32,overwrite=ov,guard_intermediate=not final_only,direct_outputs=False,joint_phase=not legacy_alignment)
                        phase=check_literal(t,d['total_qubits'])
                        counts=Counter(l.split()[0]for l in t.splitlines())
                        q2t=d['total_qubits']**2*d['toffoli_like']
                        rec=dict(**spec,q2t=q2t,qubits=d['total_qubits'],ccx=d['toffoli_like'],cx=counts['CX'],phase_terms=d['phase_terms'],hmr=d['measurement_bits'],phase_coefficients=phase,counts=d['counts'],status='verified')
                        attempts.append(rec)
                        # No claim of superiority on overall Clifford costs;
                        # select width/CCX proxy then phase and CX.
                        key=(q2t,d['phase_terms'],counts['CX'])
                        if best is None or key<best[0]:
                            best=(key,t,d,rec,dataclasses.asdict(chart))
                            print(label,'best',key,rec,flush=True)
                    except Refusal as ex:attempts.append(dict(**spec,status='refused',reason=str(ex)))
        if best is None:
            rows[label]=dict(candidate=None,attempts=attempts);(out/'receipt.json').write_text(json.dumps({'rows':rows,'elapsed_seconds':time.monotonic()-start},indent=2)+'\n');print(label,'no success',flush=True);continue
        _,text,meta,rec,chart=best
        (out/f'{label}.kmx').write_text(text)
        r=native(text,{k:v for k,v in meta.items()if k!='ledger'},out/f'{label}.kmb',97132)
        r['exact_phase_coefficients']=check_literal(text,meta['total_qubits'])
        r['literal_counts']=dict(Counter(l.split()[0]for l in text.splitlines()))
        rows[label]=dict(candidate=rec,native=r,chart=chart,ledger=meta['ledger'],attempts=attempts)
        (out/'receipt.json').write_text(json.dumps({'rows':rows,'elapsed_seconds':time.monotonic()-start},indent=2)+'\n')
        print(label,'actual',r['total_qubits'],r['toffoli_like'],r['depth'],r['literal_counts'],len(attempts),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for a in ('source','e','out'):p.add_argument(a,type=Path)
    p.add_argument('--quick',action='store_true');p.add_argument('--ordered',action='store_true');p.add_argument('--final-only',action='store_true');p.add_argument('--legacy-alignment',action='store_true');a=p.parse_args()
    run(a.source,a.e,a.out,a.quick,a.ordered,a.final_only,a.legacy_alignment)
