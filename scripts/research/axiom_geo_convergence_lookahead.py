"""Audit the remaining bounded multi-sweep structural paths on one literal
checkpoint. Full exact geometry equivalence is checked for any lower cost."""
from pathlib import Path
import argparse,json,hashlib
from axiom_loop.geometry.convergence import sweep_paths,tile_cost
from axiom_loop.geometry.rectangular_geometry import expand_tile,fuse_linear_inputs
from axiom_geo_convergence_loop import analyze,metric,safe
from axiom_geo_r52_binary_review import decode
from axiom_geo_chart_schedule import independent_poly
def run(p):
    g=decode(p);single,chart,images,terms,pivs=analyze(g);base=metric(g)
    rows=[]
    for label,ops in sweep_paths(single):
        sc=tile_cost(ops,images);r=dict(path=label,operations=sc[0],cx_equivalent=sc[1],improves=safe(sc,base));rows.append(r)
        if r['improves']:
            candidate=fuse_linear_inputs(expand_tile(ops,chart),48,144,72,images)[0];assert independent_poly(g,288)==independent_poly(candidate,288)
    return dict(sha=hashlib.sha256(p.read_bytes()).hexdigest(),base=base,paths=rows,improvement=any(x['improves']for x in rows))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('output',type=Path);o=a.parse_args();d=run(o.source);o.output.write_text(json.dumps(d,indent=2)+'\n');print(d)
