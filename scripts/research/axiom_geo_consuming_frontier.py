import json,dataclasses,argparse
from pathlib import Path
from axiom_loop.geometry.affine_chart import Chart
from axiom_loop.geometry.charts import Certificate
from axiom_loop.geometry.consuming_frontier import order,optimize,objective,profile
from axiom_geo_hyperplane_review import parse
def run(e8,e9,source,out):
    inputs={'baseline20':Chart.from_certificate(parse(source))}
    for label in ('hyperplanes','hyperplanes-portfolio-wide','hyperplanes-prefer'):
        c=json.loads((e8/(label+'.json')).read_text())['final']
        inputs[label]=Chart.from_certificate(Certificate(6,tuple(map(tuple,c['gates'])),tuple(c['output_masks'])))
    for row in json.loads((e9/'guided.json').read_text())['charts']:
        c=row['best'];inputs['guide'+str(row['guide'])]=Chart.from_certificate(Certificate(6,tuple(map(tuple,c['gates'])),tuple(c['output_masks'])))
    rows={}
    for label,c in inputs.items():
        initial=objective(c);best=c;attempts=[]
        for seed in range(10101,10109):
            ci,rr=order(c,seed);v,r=optimize(ci,seed=seed,sweeps=6,random_masks=32)
            attempts.append(dict(seed=seed,order=rr,search=r))
            if objective(v)<objective(best):best=v
        rows[label]=dict(initial=initial,final=objective(best),profile=profile(best),chart=dataclasses.asdict(best),attempts=attempts)
        print(label,initial,objective(best),flush=True)
        out.write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('e8','e9','source','out'):p.add_argument(x,type=Path)
    a=p.parse_args();run(a.e8,a.e9,a.source,a.out)
