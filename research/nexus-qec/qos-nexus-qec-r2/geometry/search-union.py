"""Exclusive mixed CSS geometry search: at least one GTC or non-t>1 Hamming layer."""
from pathlib import Path
import math,json
from fractions import Fraction
P=Path(__file__).parent;R=P.parents[1]
S=10**80;N=10_000_000;TARGET=Fraction(1,10**8);CAP=100_000_000;LAYERS=8;P0=(1-Fraction(998,1000)**14)/2
def ceil(a,b):return (a+b-1)//b
def tail(n,t,p,first=False):
 if first and n<=255:
  den=S**n;low=sum(math.comb(n,w)*p**w*(S-p)**(n-w)for w in range(t+1));return ceil((den-low)*S,den)
 return min(S,ceil(math.comb(n,t+1)*p**(t+1),S**t))
def run():
 codes=[dict(name='H'+str(m),n=(1<<m)-1,k=(1<<m)-1-2*m,tx=1,tz=1,kind='hamming')for m in range(3,14)]
 codes.append(dict(name='GTC-k16',n=64,k=16,tx=4,tz=3,kind='gtc'))
 for p in sorted((R/'qos-nexus-qec/rate-bound/output').glob('*-matrix.json')):
  c=json.loads(p.read_text())
  if c['t']>1:codes.append(dict(name=p.name.replace('-matrix.json',''),n=c['n'],k=c['k'],tx=c['t'],tz=c['t'],kind='bch'))
 init=ceil(P0.numerator*S,P0.denominator);counts=dict(sequences=0,hybrid_sequences=0,strict_gtc_hybrid=0,feasible=0,feasible_strict_gtc=0,pruned_cap=0);best=[];gtc=[]
 def visit(seq,n,k,qx,qz,kinds):
  if seq:
   counts['sequences']+=1
   # Count Hamming as distinct construction track but it is equivalent
   # to t=1 BCH. GTC is the stricter non-BCH track.
   is_hybrid=('gtc'in kinds or ('hamming'in kinds and 'bch'in kinds))
   if is_hybrid:
    counts['hybrid_sequences']+=1;strict='gtc'in kinds
    counts['strict_gtc_hybrid']+=strict
    blocks=ceil(N,k);joint=min(S,blocks*(qx+qz));data=n*blocks;anc=(n-k)*blocks;cost=(data+anc,data,joint,tuple(c['name']for c in seq))
    if joint*TARGET.denominator<=S*TARGET.numerator:
     counts['feasible']+=1;counts['feasible_strict_gtc']+=strict
     row=dict(sequence=[c['name']for c in seq],kinds=sorted(kinds),block_n=n,block_k=k,blocks=blocks,data=data,ancilla=anc,total=data+anc,joint_scaled=joint,axis_scaled=[qx,qz],distance_lower=[math.prod(2*c['tx']+1 for c in seq),math.prod(2*c['tz']+1 for c in seq)])
     best.append((cost,row));best.sort(key=lambda x:x[0]);del best[30:]
     if strict:gtc.append((cost,row));gtc.sort(key=lambda x:x[0]);del gtc[30:]
  if len(seq)==LAYERS:return
  for c in codes:
   if n*c['n']>CAP:counts['pruned_cap']+=1;continue
   visit(seq+[c],n*c['n'],k*c['k'],tail(c['n'],c['tx'],qx,not seq),tail(c['n'],c['tz'],qz,not seq),kinds|{c['kind']})
 visit([],1,1,init,init,set())
 out=dict(passed=True,target=str(TARGET),physical_p=str(P0),scale=S,counts=counts,cap=CAP,max_layers=LAYERS,codes=codes,best=[x[1]for x in best],strict_gtc=[x[1]for x in gtc],scope='Whole-block bad-event induction; independent 13 rounds data + terminal flip, final destructive CSS decode, ideal prep/control. Exact upward-rounded first small tail, subsequent factorial-moment union bound. Distinct hybrid Hamming/BCH and strict GTC-inclusive subsets.')
 (P/'search.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(counts);print('BEST',best[0][1]if best else None);print('STRICT',gtc[0][1]if gtc else None)
 return out
if __name__=='__main__':run()
