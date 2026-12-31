"""Bounded strict GTC-inclusive asymmetric CSS concatenation search."""
from pathlib import Path
import math,json
from fractions import Fraction
from search import P0,S,N,TARGET,ceil,pow_up
P=Path(__file__).parent;R=P.parents[1];CAP=367_244_874;MAXL=6;RATECAP=367_244_874
def upper(n,t,p,first=False):
 if p==S:return S
 if first and n<=255:
  den=S**n;low=sum(math.comb(n,w)*p**w*(S-p)**(n-w)for w in range(t+1));return ceil((den-low)*S,den)
 k=t+1;u=min(S,ceil(math.comb(n,k)*p**k,S**t))
 if n*p<=S//10000:return u
 rnum=(n-k)*p;rden=(k+1)*(S-p)
 if rnum>=rden:return u
 first=ceil(math.comb(n,k)*p**k*pow_up(S-p,n-k),S**k)
 return min(u,ceil(first*rden,rden-rnum),S)
def run():
 codes=[];sym=[]
 # For Hamming one-sided outer check spaces, exact dual containment because
 # both are subspaces of the same self-orthogonal Hamming row span.
 for m in range(3,14):
  n=2**m-1
  for tx,tz in [(1,1),(0,1),(1,0)]:
   c=dict(name=f'H{m}'if tx==tz else f'H{m}({tx},{tz})',n=n,k=n-m*(tx+tz),tx=tx,tz=tz,kind='hamming')
   (sym if tx==tz else codes).append(c)
 # Nested same-field BCH rows: both check spaces lie in maximum
 # dual-containing source row span. Distinct axes can have different radii.
 # Full source basis/containment will be checked for any selected type.
 by={}
 for p in (R/'qos-nexus-qec/rate-bound/output').glob('*-matrix.json'):
  x=json.loads(p.read_text());by.setdefault(x['n'],{})[x['t']]=x['rank_H']
 for n,rs in by.items():
  rs[0]=0;rs[1]=(n+1).bit_length()-1
  for tx in sorted(rs):
   for tz in sorted(rs):
    if tx+tz==0 or max(tx,tz)<=1:continue
    c=dict(name=f'n{n}-t{tx}'if tx==tz else f'B{n}({tx},{tz})',n=n,k=n-rs[tx]-rs[tz],tx=tx,tz=tz,kind='bch')
    (sym if tx==tz else codes).append(c)
 sym += [dict(name='GTC-k16',n=64,k=16,tx=4,tz=3,kind='gtc'),dict(name='GTC-k16-swap',n=64,k=16,tx=3,tz=4,kind='gtc')]
 init=ceil(P0.numerator*S,P0.denominator);counts=dict(sequences=0,strict_gtc=0,feasible=0,prune_rate=0,prune_block=0,prune_symmetry=0,prune_saturated=0);best=[]
 def visit(seq,n,k,qx,qz,g):
  if seq:
   counts['sequences']+=1
   if g:
    counts['strict_gtc']+=1
    blocks=ceil(N,k);data=n*blocks;anc=(n-k)*blocks;joint=blocks*(qx+qz);cost=(data+anc,joint,tuple(x['name']for x in seq))
    if joint*TARGET.denominator<=S and data+anc<=RATECAP:
     counts['feasible']+=1
     row=dict(sequence=[x['name']for x in seq],types=seq,block_n=n,block_k=k,blocks=blocks,data=data,ancilla=anc,total=data+anc,joint_scaled=joint,axis_scaled=[qx,qz],distance_lower=[math.prod(2*x['tx']+1 for x in seq),math.prod(2*x['tz']+1 for x in seq)])
     best.append((cost,row));best.sort(key=lambda x:x[0]);del best[30:]
  if len(seq)==MAXL:return
  for c in sym+codes:
   # Asymmetric correction matched to the weaker accumulated axis, and
   # only after it becomes asymmetric. This restricts the search honestly.
   if c['tx']!=c['tz'] and c['kind']!='gtc':
    if qx==qz or((qx>qz)!=(c['tx']>c['tz'])):counts['prune_symmetry']+=1;continue
   n1=n*c['n'];k1=k*c['k']
   if n1>CAP:counts['prune_block']+=1;continue
   if (2*n1-k1)*N>RATECAP*k1:counts['prune_rate']+=1;continue
   cg=g or c['kind']=='gtc'
   # If no GTC yet, at least one future GTC incurs factor4 in n/k.
   if not cg and (8*n1-k1)*N>RATECAP*k1:counts['prune_rate']+=1;continue
   x=upper(c['n'],c['tx'],qx,not seq);y=upper(c['n'],c['tz'],qz,not seq)
   if x==S or y==S:counts['prune_saturated']+=1;continue
   visit(seq+[c],n1,k1,x,y,cg)
 visit([],1,1,init,init,False)
 out=dict(passed=True,target=str(TARGET),physical_cap=RATECAP,data_cap=CAP,max_layers=MAXL,scale=S,counts=counts,code_types=sym+codes,selected=best[0][1]if best else None,top=[x[1]for x in best],scope='Strict GTC-inclusive, asymmetric weak-axis-matched CSS geometry; no claim complete arbitrary asymmetric search. Sound rate lower bound prunes target footprint. Exact upward-rounded subset and decreasing-binomial-ratio bounds.')
 (P/'asymmetric.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(counts);print(out['selected'])
 return out
if __name__=='__main__':run()
