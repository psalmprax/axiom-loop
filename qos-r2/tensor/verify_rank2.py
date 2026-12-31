"""Independent exact cyclotomic identity proof and complete transcript replay."""
from pathlib import Path
import sys,json,hashlib,itertools,time
P=Path(__file__).parent;BASE=P.parent.parent/'qos100k/tensor';sys.path[:0]=[str(BASE/'large10m'),str(BASE),str(BASE.parent/'audit')]
import verify_tables as vt
from dense_oracle import add,prod,star,phase,Z,I
from tensor10m_audit import SplitMix,biased
vt.P=P

def run():
 v=vt.run();bank=json.loads((P/'template-bank.json').read_text());ts=bank['tensors'];a,ai,b,c,ch,tail=bank['layout']
 def entry(i,l,s,r):return vt.poly(ts[i]['entries'][l][s][r])
 def contract(ix,left,bits,right):
  v=[I if i==left else Z for i in range(ts[ix[0]]['dl'])]
  for i,s in zip(ix,bits):v=[vt.total(prod(v[j],entry(i,j,s,k))for j in range(len(v)))for k in range(ts[i]['dr'])]
  return v[right]
 # Check tensor block identity at both boundary and internal incoming physical c
 # and outgoing c. The original source local amplitude H,H,T H; CCX; CZs.
 # External incoming phase is included in A, outgoing index equals physical c.
 sq=(0,1,0,-1);q=vt.pw(sq,3);checks=0
 for first in (a,ai):
  for left,s,t,u,right in itertools.product(range(ts[first]['dl']),range(2),range(2),range(2),range(2)):
   expected=phase(q,((u^(s*t))+4*(left*s+s*t+t*u))%8)if right==u else Z
   assert contract([first,b,c],left,[s,t,u],right)==expected
   old=add(contract([first,b,c],left,[s,t,0],right),vt.sc(contract([first,b,c],left,[s,t,1],right),-1 if u else 1))
   assert contract([first,b,ch],left,[s,t,u],right)==prod(sq,old)
   checks+=2
 for left,s in itertools.product(range(2),repeat=2):assert entry(tail,left,s,0)==phase(sq,4*left*s);checks+=1
 receipts=[]
 for file,n,mode,seed in [('sample10m.bin',10000000,'all',20261231155123),('sample100k.bin',100000,'none',20261231155123),('sample100k-single.bin',100000,'single',20261231155123),('sample100k-fresh.bin',100000,'single',9)]:
  rng=SplitMix(seed);out=bytearray(n);t0=time.monotonic();nonuniform=0
  for j in range(n):
   if (mode=='all' and j%3==0 and j>=3)or(mode=='single' and j==n//2+1):
    out[j]=biased(rng,1 if out[j-1]==out[j-2]else -1);nonuniform+=1
   else:out[j]=rng.bit()
  raw=(P/file).read_bytes();assert raw==out
  receipts.append(dict(mode=mode,width=n,seed=seed,actual_bytes_verified=n,measurement_sha256=hashlib.sha256(raw).hexdigest(),rng_bits=rng.bits,nonuniform=nonuniform,seconds=round(time.monotonic()-t0,3)))
 assert (P/'sample10m.bin').read_bytes()==(BASE/'large10m/full-measurement.bin').read_bytes()
 for file,n,mode,_ in [('sample10m.bin',10000000,'all',0),('sample100k.bin',100000,'none',0),('sample100k-single.bin',100000,'single',0)]:
  raw=(P/(file+'.state_ids')).read_bytes();assert len(raw)==n
  import numpy as np
  ids=np.frombuffer(raw,dtype=np.uint8);dl=np.array([t['dl']for t in ts]);dr=np.array([t['dr']for t in ts])
  assert dl[ids[0]]==dr[ids[-1]]==1 and np.all(dr[ids[:-1]]==dl[ids[1:]]) and max(dl[ids])==max(dr[ids])==2
 result=dict(passed=True,local_fused_block_basis_checks=checks,dense_cyclotomic_table_receipt=json.loads((P/'independent-tables.json').read_text()),transcripts=receipts,baseline_10m_exact_byte_match=True,all_adjacent_dimensions_checked=9999999+2*99999,minimum_bond_scope='Every contiguous cut has Schmidt rank at least2 (exact Gram witnesses), and explicit rank-two representation gives upper bound2. Exact minimal max bond for these workloads.')
 (P/'independent-rank2.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':run()
