"""Refeed exact compiled result. Only strict same-function Pareto wins are accepted."""
import gzip,json,hashlib,time
from pathlib import Path
from optimizer_v3 import optimize
from benchmark import canonical,count
D=Path(__file__).parent
for tag in ['primary','heldout']:
 p=D/'output'/f'{tag}-v3-optimized.json.gz'
 with gzip.open(p,'rb')as f:raw=f.read()
 x=json.loads(raw);oldhash=hashlib.sha256(raw).hexdigest();g=x['gates'];rows=[]
 for i in range(3):
  r=optimize(x['qubits'],g,deep=False);a=r['gates'];rc=r['receipt'];old=count(g);new=count(a)
  assert rc['verified'] and rc['skipped_components']==0
  improved=len(a)<len(g) and new.get('CCX',0)<=old.get('CCX',0)
  rows.append({'iteration':i+1,'old_ops':len(g),'new_ops':len(a),'old_CCX':old.get('CCX',0),'new_CCX':new.get('CCX',0),'strict_win':improved,'source_gate_hash':rc['source_gate_hash'],'candidate_gate_hash':rc['candidate_gate_hash'],'all_rewrites_verified':True})
  if not improved:break
  g=a
 assert len(g)==len(x['gates']),'new genuine wins require independent full native replay'
 (D/'output'/f'{tag}-refeed.json').write_text(json.dumps({'passed':True,'tag':tag,'source_canonical_sha256':oldhash,'iterations':rows,'scope':'exact bounded portfolio saturation, not universal minimum total gates'},indent=2))
