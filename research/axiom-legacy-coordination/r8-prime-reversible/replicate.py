"""Predeclared second source panel, identical search budget and implementation."""
import argparse,json,hashlib
from pathlib import Path
import prime_coordinates as p
from axiom_loop.quantum import symbolic_reversible_designer as r6

def cases(repo):
 specs=[('docs/evidence/axiom-symbolic-reversible-designer-r6.json',['connected-quadratic-16-0','connected-quadratic-32-0','connected-quadratic-64-0','connected-quadratic-128-0']),('docs/evidence/axiom-symbolic-fanout-r61.json',['vector-family-16-1','vector-family-64-1']),('docs/evidence/symbolic-r6-independent/symbolic-reversible-results.json',['connected_quadratic_32_823207_1','connected_quadratic_128_8212807_1'])]
 for file,names in specs:
  path=repo/file;rows=json.loads(path.read_text())['rows'];by={x.get('name',x.get('id')):x for x in rows}
  for name in names:
   x=by[name];n=x['n'];yield {'name':name,'n':n,'source':r6.canonical(n,x.get('source',x.get('source_gates'))),'incumbent':r6.canonical(n,x.get('selected',x.get('selected_gates'))),'witness':x.get('coordinate_witness'),'origin':file,'origin_sha256':p.sha(path)}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('repository',type=Path);a.add_argument('output',type=Path);x=a.parse_args();p.SEED=80184031;p.cases=cases;d=p.experiment(x.repository,4);d['replication_source_sha256']=hashlib.sha256(Path(p.__file__).read_bytes()).hexdigest();x.output.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
