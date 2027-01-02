from closure import *
from random import Random
import json,time,sys,hashlib
SEED=871237
def main():
 rng=Random(SEED);rows=[]
 for n in range(3,9):
  c=Circuit(n,(("H",0),("T",0)),plus_mask=(1<<n)-2)
  t=time.perf_counter();r=compress(c);setup=time.perf_counter()-t
  assert verify(c,r)
  words=[tuple(rng.randrange(2) for _ in range(rng.randrange(12,25))) for _ in range(24)]
  start=time.perf_counter();base=[]
  for w in words:
   v=c.initial()
   for a in w:v=c.advance(v,a)
   base.append(v[c.final])
  dense=time.perf_counter()-start
  start=time.perf_counter();out=[r["model"].predict(w) for w in words];compressed=time.perf_counter()-start
  assert base==out
  # Stronger structured baseline: active-wire product factorization.
  c1=Circuit(1,(("H",0),("T",0)));scale=ONE
  for _ in range(n-1):scale*=R
  start=time.perf_counter();factor=[]
  for w in words:
   v=c1.initial()
   for a in w:v=c1.advance(v,a)
   factor.append(v[0]*scale)
  factor_s=time.perf_counter()-start;assert factor==out
  rows.append(dict(qubits=n,dense_dim=1<<n,rank=r["rank"],full_basis_elements=(1<<n)*r["rank"],reduced_operator_elements=2*r["rank"]**2,query_count=len(words),output_sha256=hashlib.sha256(json.dumps([v.wire() for v in out],separators=(",",":")).encode()).hexdigest(),setup_s=setup,dense_s=dense,compressed_s=compressed,elapsed_ratio=dense/compressed,end_to_end_ratio=dense/(setup+compressed),factor_s=factor_s,compressed_vs_factor=factor_s/compressed))
 return dict(seed=SEED,rows=rows)
if __name__=="__main__":
 r=main();print(json.dumps(r,indent=2))
 if len(sys.argv)>1:
  with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
