"""Independent gauge preservation of CSS spans and individual logical labels."""
import json,hashlib
from geometry_audit import pairs,P
from css_verify import reduce_rows,member
d=P.parent/'geometry';a=json.load(open(d/'matrices.json'));b=json.load(open(d/'gauged-matrices.json'));rows=[]
assert b['source_matrix_sha256']==hashlib.sha256((d/'matrices.json').read_bytes()).hexdigest()
for name,x,y in [(n,v,b['base'][n])for n,v in a['base'].items()]+[(f'composite-{i}',x,y)for i,(x,y)in enumerate(zip(a['explicit_small_combinations'],b['explicit_small_combinations']))]:
 assert x['n']==y['n']and x['k']==y['k']
 for H,L in [('sx','lx'),('sz','lz')]:
  u,v=reduce_rows(x[H]),reduce_rows(y[H]);assert all(member(z,u)for z in y[H])and all(member(z,v)for z in x[H])
  assert len(x[L])==len(y[L]) and all(member(m^n,u)for m,n in zip(x[L],y[L]))
 r=pairs(y);r.update(name=name,old_logical_weight=sum(v.bit_count()for k in('lx','lz')for v in x[k]),new_logical_weight=sum(v.bit_count()for k in('lx','lz')for v in y[k]))
 rows.append(r)
out=dict(passed=True,problem_id='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116',source_matrix_sha256=b['source_matrix_sha256'],gauged_matrix_sha256=hashlib.sha256((d/'gauged-matrices.json').read_bytes()).hexdigest(),all_individual_logical_labels_preserved=True,rows=rows)
(P/'gauge-independent.json').write_text(json.dumps(out,indent=2));print([(x['name'],x['old_logical_weight'],x['new_logical_weight'])for x in rows])
