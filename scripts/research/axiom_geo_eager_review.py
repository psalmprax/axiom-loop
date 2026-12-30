import json, argparse
from pathlib import Path
from collections import Counter
from axiom_loop.geometry.affine_chart import Chart,compile_eager
from axiom_geo_hyperplane_review import check_literal,native,parse
from axiom_loop.geometry.charts import Certificate

def run(source,results,out):
    base=parse(source)
    rr={}
    for label,rep in json.loads(results.read_text())['results'].items():
        c=rep['chart'];chart=Chart(c['n'],tuple(map(tuple,c['gates'])),tuple(c['outputs']))
        row={}
        for h in [False,True]:
            text,meta=compile_eager(chart,h)
            key='hmr' if h else 'unitary';stem=f'{label}-eager-{key}'
            phases=check_literal(text,meta['total_qubits'])
            (out/f'{stem}.kmx').write_text(text)
            r=native(text,meta,out/f'{stem}.kmb',85192)
            r['exact_branch_phase_coefficients']=phases
            r['literal_gate_counts']=dict(Counter(l.split()[0] for l in text.splitlines()))
            row[key]=r
        rr[label]=row
    (out/'eager-review.json').write_text(json.dumps(rr,indent=2)+'\n')
    print(rr)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for a in ('source','results','out'):p.add_argument(a,type=Path)
    a=p.parse_args();run(a.source,a.results,a.out)
