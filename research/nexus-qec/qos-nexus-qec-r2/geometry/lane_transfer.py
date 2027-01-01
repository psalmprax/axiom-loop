"""Dependent hybrid search using separately verified first-layer lane certificate."""
from pathlib import Path
import math,json,hashlib
from fractions import Fraction
from search import S,N,TARGET,ceil,tail
P=Path(__file__).parent;R=P.parents[1];CAP=367_244_874;MAXL=7
LANE=R/'qos-nexus-qec-r2/lane/receipt.json'
def run():
 lr=json.loads(LANE.read_text());assert lr['passed']and lr['independent_exact_histogram_match']
 q0=[]
 for b in ('x','z'):
  q=max(Fraction(x['first_upper']['numerator'],x['first_upper']['denominator'])for x in lr['basis_lane_bounds'][b]);q0.append(ceil(q.numerator*S,q.denominator))
 defs=json.loads((P/'asymmetric.json').read_text())['code_types'];start=dict(name='n31-t2',n=31,k=11,tx=2,tz=2,kind='bch')
 counts=dict(sequences=0,hybrids=0,strict_gtc=0,feasible=0,strict_gtc_feasible=0,prune_rate=0,prune_block=0,prune_saturated=0,prune_direction=0)
 leaders=[];gtc=[]
 def visit(seq,n,k,qx,qz,kinds):
  counts['sequences']+=1
  if len(kinds)>1:
   counts['hybrids']+=1;strict='gtc'in kinds;counts['strict_gtc']+=strict
   blocks=ceil(N,k);data=n*blocks;anc=(n-k)*blocks;joint=blocks*k*(qx+qz);cost=(data+anc,joint,tuple(x['name']for x in seq))
   if joint*TARGET.denominator<=S and data+anc<=CAP:
    counts['feasible']+=1;counts['strict_gtc_feasible']+=strict
    row=dict(sequence=[c['name']for c in seq],types=seq,block_n=n,block_k=k,blocks=blocks,data=data,ancilla=anc,total=data+anc,joint_scaled=joint,axis_scaled=[qx,qz],distance_lower=[math.prod(2*x['tx']+1 for x in seq),math.prod(2*x['tz']+1 for x in seq)])
    leaders.append((cost,row));leaders.sort(key=lambda x:x[0]);del leaders[30:]
    if strict:gtc.append((cost,row));gtc.sort(key=lambda x:x[0]);del gtc[30:]
  if len(seq)==MAXL:return
  for c in defs:
   if c['tx']!=c['tz'] and c['kind']!='gtc'and ((qx>qz)!=(c['tx']>c['tz'])):counts['prune_direction']+=1;continue
   n1=n*c['n'];k1=k*c['k']
   if n1>CAP:counts['prune_block']+=1;continue
   if (2*n1-k1)*N>CAP*k1:counts['prune_rate']+=1;continue
   x=tail(c['n'],c['tx'],qx);y=tail(c['n'],c['tz'],qz)
   if x==S or y==S:counts['prune_saturated']+=1;continue
   visit(seq+[c],n1,k1,x,y,kinds|{c['kind']})
 visit([start],31,11,*q0,{'bch'})
 out=dict(passed=True,target=str(TARGET),physical_cap=CAP,max_layers=MAXL,scale=S,source_lane_receipt_sha256=hashlib.sha256(LANE.read_bytes()).hexdigest(),first_lane_worst_upward=q0,counts=counts,selected=leaders[0][1]if leaders else None,strict_gtc_selected=gtc[0][1]if gtc else None,top=[x[1]for x in leaders],strict_top=[x[1]for x in gtc],scope='Dependent reuse of independently audited actual first-layer decoder per-lane upper bounds. Subsequent per-lane monotone binomial tail on independent child blocks, union over ALL padded logical lanes and both axes. No new lane histogram or physical shots. Hamming code is t=1 BCH equivalent; strict GTC subset separate. Weak-axis-matched asymmetric search, not universal.')
 (P/'lane-transfer.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(counts);print(out['selected']);print(out['strict_gtc_selected'])
if __name__=='__main__':run()
