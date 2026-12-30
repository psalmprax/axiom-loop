import json, math, hashlib
from pathlib import Path
p=Path(__file__).parent
r=[json.loads(line) for line in (p/'receipts.jsonl').read_text().splitlines()]
s=json.loads((p/'summary.json').read_text())
assert len(r)==16 and math.gcd(999983,10**9)==1
assert len({(x['module_t'],x['holonomy']) for x in r})==16
assert len({x['input_sha256'] for x in r})==16
for x in r:
 t,h=x['module_t'],x['holonomy']
 assert x['raw_rank']==[[6+2*t,4+t,2],[2+2*t,t,0],[4+2*t,2+t,0],[4+2*t,2+t,1]][h]
 assert x['executed']==x['pass']+x['counterexample']+x['failure']
 assert x['domain_count']==10**9 and x['failure']==0
 # Verify actual oracle rank stream digest against theorem's exact repeated expected output.
 out=bytes(x['raw_rank']+[int(h==0)])*x['executed']
 assert hashlib.sha256(out).hexdigest()==x['result_sha256']
assert sum(x['domain_count'] for x in r)==s['analytic_domain']==16000000000
assert sum(x['executed'] for x in r)==s['executed']
assert sum(x['pass'] for x in r)==s['pass']
assert sum(x['counterexample'] for x in r)==s['counterexamples']
assert s['failed']==0
c=json.loads((p/'controls.json').read_text()); assert c['binary_matrices_executed']==sum(x['binary_matrices'] for x in c['pairs'])
assert c['typed_maps']==sum(x['hom'] for x in c['pairs']) and c['failed']==0
print(json.dumps({'families_verified':len(r),'analytic_domain':s['analytic_domain'],'actually_executed':s['executed'],'oracle_output_sha256_verified':16,'control_matrices':c['binary_matrices_executed'],'control_type_pairs':c['type_pairs'],'failed':0},indent=2))
