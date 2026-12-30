"""Equal-budget joint peak-live/Clifford challenge followed by literal replay."""
import argparse, dataclasses, json
from pathlib import Path
from collections import Counter
from axiom_loop.geometry.affine_chart import Chart,compile_eager,optimize_joint
from axiom_geo_hyperplane_review import parse,native,check_literal
from axiom_loop.geometry.charts import Certificate
def run(source,e,out):
    base=Chart.from_certificate(parse(source));rows={}
    candidates={'baseline20':base}
    for name in ['hyperplanes','hyperplanes-portfolio-wide','hyperplanes-prefer']:
        d=json.loads((e/(name+'.json')).read_text())['final']
        candidates[name]=Chart.from_certificate(Certificate(6,tuple(map(tuple,d['gates'])),tuple(d['output_masks'])))
    for label,chart in candidates.items():
        portfolio=[]
        for seed in range(83500,83508):
            c,info=optimize_joint(chart,seed)
            portfolio.append((tuple(info['final']),seed,c,info))
        _,seed,c,info=min(portfolio,key=lambda a:(a[0],a[1]))
        r={'seed':seed,'search':info,'all_seeds':[{'seed':s,'objective':o}for o,s,_,_ in portfolio],'chart':dataclasses.asdict(c),'circuits':{}}
        for mode,h in [('unitary',False),('hmr',True)]:
            text,meta=compile_eager(c,h);phases=check_literal(text,meta['total_qubits'])
            stem=f'{label}-{mode}';(out/f'{stem}.kmx').write_text(text)
            rr=native(text,meta,out/f'{stem}.kmb',83721);rr['exact_branch_phase_coefficients']=phases;rr['literal_gate_counts']=dict(Counter(l.split()[0]for l in text.splitlines()))
            rr['local_q2t']=meta['total_qubits']**2*meta['toffoli_like'];r['circuits'][mode]=rr
        rows[label]=r
        print(label,info['final'],r['circuits']['hmr'],flush=True)
    (out/'joint-review.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('source','e','out'):p.add_argument(x,type=Path)
    a=p.parse_args();run(a.source,a.e,a.out)
