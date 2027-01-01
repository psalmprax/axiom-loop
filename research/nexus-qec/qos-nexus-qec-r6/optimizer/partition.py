"""Exact disjoint 10-trillion virtual rank intervals over actual d31 order-2/3 categorical faults."""
from pathlib import Path
from itertools import product
from math import comb,prod
import hashlib,json,random,sys
D=Path(__file__).parent;R=D.parent.parent
SHARDS=10_000_000_000_000
A=(1,3,15)
def combinations_rank(ids):return sum(comb(a,j)for j,a in enumerate(ids,1))
def combinations_unrank(n,k,rank):
 if not 0<=rank<comb(n,k):raise ValueError('combination rank')
 out=[]
 for j in range(k,0,-1):
  lo=j-1;hi=n-1
  while lo<hi:
   mid=(lo+hi+1)//2
   if comb(mid,j)<=rank:lo=mid
   else:hi=mid-1
  out.append(lo);rank-=comb(lo,j);n=lo
 assert rank==0
 return list(reversed(out))
def digits(x,a,k):
 out=[]
 for _ in range(k):x,r=divmod(x,a);out.append(r)
 assert x==0
 return list(reversed(out))
class Domain:
 def __init__(self,counts):
  self.counts=counts;self.groups=[];offset=0
  for order in (2,3):
   for ks in product(range(order+1),repeat=3):
    if sum(ks)!=order or any(k>counts[a]for a,k in zip(A,ks)):continue
    dims=[comb(counts[a],k)*a**k for a,k in zip(A,ks)]
    w=prod(dims);self.groups.append((ks,dims,offset,w));offset+=w
  self.total=offset
 def unrank(self,r):
  if not 0<=r<self.total:raise ValueError('domain rank')
  for ks,ds,o,w in self.groups:
   if o<=r<o+w:break
  q=r-o;parts=[]
  for a,k,d in list(zip(A,ks,ds))[::-1]:
   q,t=divmod(q,d);comb_rank,alt=divmod(t,a**k)
   ids=combinations_unrank(self.counts[a],k,comb_rank);alts=digits(alt,a,k)
   parts.extend((a,i,j)for i,j in zip(ids,alts))
  assert q==0
  return sorted(parts)
 def rank(self,pattern):
  if list(pattern)!=sorted(pattern)or len(set((a,i)for a,i,j in pattern))!=len(pattern):raise ValueError('noncanonical or duplicate fault location')
  if any(a not in A or not 0<=i<self.counts[a]or not 0<=j<a for a,i,j in pattern):raise ValueError('fault out of domain')
  ks=tuple(sum(a==b for b,i,j in pattern)for a in A)
  for kk,ds,o,w in self.groups:
   if kk==ks:break
  else:raise ValueError('order outside domain')
  val=0
  for a,k,d in zip(A,ks,ds):
   xs=[(i,j)for b,i,j in pattern if a==b];alt=0
   for _,j in xs:alt=alt*a+j
   r=combinations_rank([i for i,j in xs])*a**k+alt;assert r<d;val=val*d+r
  return o+val
 def interval(self,s):
  if not 0<=s<SHARDS:raise ValueError('shard id')
  q,r=divmod(self.total,SHARDS);lo=s*q+min(s,r);return lo,lo+q+(s<r)
 def shard(self,rank):
  if not 0<=rank<self.total:raise ValueError('rank')
  q,r=divmod(self.total,SHARDS);first=r*(q+1)
  return rank//(q+1) if rank<first else r+(rank-first)//q
def main():
 for p in (R/'qos-nexus-qec-r3/circuit/deps',R/'qos-nexus-qec-r2/circuit'):sys.path.insert(0,str(p))
 from projected_bound import full_circuit
 old=json.loads((R/'qos-nexus-qec-r5/core/coverage.json').read_text());c,_=full_circuit('x',31)
 h=hashlib.sha256(str(c).encode()).hexdigest();assert h==old['prior_circuit_sha256']
 # Actual physical location catalog: gate instruction index, target tuples.
 catalog={a:[]for a in A}
 for idx,ins in enumerate(c):
  op=ins.name;t=ins.targets_copy()
  if op in ('X_ERROR','Z_ERROR','Y_ERROR'):a=1;w=1
  elif op=='DEPOLARIZE1':a=3;w=1
  elif op=='DEPOLARIZE2':a=15;w=2
  else:continue
  assert len(t)%w==0
  for j in range(0,len(t),w):catalog[a].append([idx,[x.value for x in t[j:j+w]]])
 counts={a:len(v)for a,v in catalog.items()};assert counts=={int(k):v for k,v in old['categorical_location_counts'].items()}
 dm=Domain(counts);want=sum(int(old['exact_distinct_patterns_by_number_of_faulty_locations'][str(i)])for i in (2,3));assert dm.total==want
 q,r=divmod(dm.total,SHARDS);assert q>0 and dm.interval(0)[0]==0 and dm.interval(SHARDS-1)[1]==dm.total
 rng=random.Random(741);ranks={0,dm.total-1};shards={0,SHARDS-1,r-1,r}
 for _,_,o,w in dm.groups:ranks.update([o,o+w-1])
 for i in range(5000):ranks.add(rng.randrange(dm.total));shards.add(rng.randrange(SHARDS))
 for s in shards:
  if 0<=s<SHARDS:
   lo,hi=dm.interval(s);ranks.update([lo,hi-1]);assert dm.shard(lo)==dm.shard(hi-1)==s
   if s+1<SHARDS:assert dm.interval(s+1)[0]==hi
 for x in ranks:
  pat=dm.unrank(x);assert dm.rank(pat)==x
  s=dm.shard(x);lo,hi=dm.interval(s);assert lo<=x<hi
  for a,i,j in pat:assert len(catalog[a][i][1])==(2 if a==15 else 1)
 # Independent tiny explicit enumeration for collision and coverage proof control.
 small=Domain({1:2,3:2,15:1});tiny=set()
 for x in range(small.total):
  pat=tuple(small.unrank(x));assert pat not in tiny and small.rank(pat)==x;tiny.add(pat)
 from itertools import combinations
 locs=[(a,i)for a,n in small.counts.items()for i in range(n)]
 exact={tuple(sorted((a,i,j)for (a,i),j in zip(xs,alts)))for k in(2,3)for xs in combinations(locs,k)for alts in product(*(range(a)for a,i in xs))}
 assert tiny==exact
 # Compact actual location order fingerprint, no resource pretending.
 locsha=hashlib.sha256(json.dumps(catalog,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 result={'passed':True,'circuit_sha256':h,'prior_count_receipt_sha256':hashlib.sha256((R/'qos-nexus-qec-r5/core/coverage.json').read_bytes()).hexdigest(),'actual_location_catalog_sha256':locsha,'location_counts':counts,'domain_orders':[2,3],'distinct_patterns':str(dm.total),'virtual_shards':SHARDS,'large_shards':r,'large_shard_size':q+1,'small_shards':SHARDS-r,'small_shard_size':q,'groups':[{'counts':ks,'offset':str(o),'count':str(w)}for ks,ds,o,w in dm.groups],'rank_unrank_checks':len(ranks),'shard_boundary_checks':len(shards),'tiny_exhaustive_patterns':len(tiny),'actual_full_domain_fault_simulations':0,'scope':'Actual d31 X original R4 noisy circuit categorical physical locations; rank order by fault cardinality, category multiplicity, colex location combinations and base-a alternative digits. Exact contiguous nonempty disjoint 10T partition, analytically covers domain; rank/unrank checks not fault simulations or LLM executions.'}
 (D/'partition-receipt.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
