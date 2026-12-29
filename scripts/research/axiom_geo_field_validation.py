"""Fresh finite-field maps. Invariance search sees only input/output maps,
not the multiplication polynomial or labelled subfield. Generate candidates
then lower through the independent scalar verifier and native gate backend.
"""
from pathlib import Path
import argparse,json,time
from axiom_loop.geometry.charts import discover,verify,anf_baseline,linear_symmetry_group
from axiom_r51_reassembly import power
def main(o):
    rows=[]
    for n,p in ((3,11),(4,19),(4,25)):
        t=[sum(((power(x,(1<<n)-2,p)>>j)&1)<<x for x in range(1<<n))for j in range(n)]
        base=anf_baseline(n,t);group,checked=linear_symmetry_group(n,t)
        r=dict(bits=n,modulus=p,target=t,baseline=base.to_dict(),baseline_count=base.and_count,automorphism_count=len(group),automorphism_trials=checked,group=group,variants={})
        for rule in ('balanced','group'):
            start=time.monotonic();c,m=discover(n,t,beam=32,max_gates=6,max_dimension=10,rule=rule,products_cap=1_000_000)
            if c:assert verify(c,t)
            r['variants'][rule]=dict(count=c.and_count if c else None,certificate=c.to_dict()if c else None,metrics=m,seconds=time.monotonic()-start)
        rows.append(r);print(n,p,base.and_count,len(group),[(k,v['count'],v['metrics']['products'])for k,v in r['variants'].items()],flush=True)
    Path(o.output).write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');main(p.parse_args())
