"""Direct transfer of the earlier R13 rank42 GF4096 multiplication and moving frame to QOS.
Generates native literal tiles, proves each maps dirty target z -> z+a*b.
"""
import json,hashlib,sys
from pathlib import Path
R=Path(sys.argv[1]) if len(sys.argv)>1 else Path('qos-repo')
O=Path(__file__).parent
P=R/'research/narrow889-multirow/rank42'
terms=json.loads((P/'prior-plan.json').read_text())['terms'];moving=json.loads((P/'literal-ops.json').read_text())
assert len(terms)==42
def mul(a,b):
 y=0
 while b:
  if b&1:y^=a
  a<<=1
  if a&4096:a^=0x1053
  b>>=1
 return y
def inds(x):return [i for i in range(12)if x>>i&1]
def naive(triples):
 out=[]
 for a,b,w in triples:
  A,B,C=map(inds,(a,b,w));p,q,r=A[0],B[0]+12,C[0]+24
  before=[[33,i,p]for i in A[1:]]+[[33,i+12,q]for i in B[1:]]+[[33,r,i+24]for i in C[1:]]
  out+=before+[[49,p,q,r]]+before[::-1]
 return out
school=naive([(1<<i,1<<j,mul(1<<i,1<<j))for i in range(12)for j in range(12)])
rank=naive(terms)
def validate(gates):
 s=[{1<<i}for i in range(36)]
 for op,*ids in gates:
  if op==33:a,b=ids;s[b]^=s[a]
  elif op==49:
   a,b,c=ids;products=set()
   for x in s[a]:
    for y in s[b]:products.symmetric_difference_update({x|y})
   s[c]^=products
  else:raise ValueError('gate')
 for k in range(24):
  if s[k]!={1<<k}:return False
 for k in range(12):
  exp={1<<(24+k)}|{(1<<i)|(1<<(12+j))for i in range(12)for j in range(12)if mul(1<<i,1<<j)>>k&1}
  if s[24+k]!=exp:return False
 return True
rows=[]
for name,ops in [('schoolbook',school),('rank42_unshared',rank),('rank42_moving',moving)]:
 assert validate(ops)
 controls=sum(not validate(ops[:i]+ops[i+1:])for i in range(len(ops))if ops[i][0]==49)
 assert controls==sum(g[0]==49 for g in ops)
 path=O/(name+'.tile');path.write_text(str(len(ops))+'\n'+'\n'.join(' '.join(map(str,g)) for g in ops)+'\n')
 rows.append({'name':name,'ops':len(ops),'CX':sum(g[0]==33 for g in ops),'CCX':sum(g[0]==49 for g in ops),'removed_CCX_controls_detected':controls,'tile_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
r={'passed':True,'field':'GF(2^12), 0x1053','input_width':36,'arbitrary_dirty_target':True,'exact_ANF_output_coordinates':108,'basis_pairs_per_tile':144,'prior_terms_sha256':hashlib.sha256((P/'prior-plan.json').read_bytes()).hexdigest(),'prior_literal_sha256':hashlib.sha256((P/'literal-ops.json').read_bytes()).hexdigest(),'tiles':rows,'scope':'earlier exact rank42 and moving-frame refeed transferred to a NEW finite-field workload; does not change original R1 QOS benchmarks, no global tensor rank optimality claim.'}
(O/'field-tiles-receipt.json').write_text(json.dumps(r,indent=2));print(r)
