"""Exact interval DP on existing R2 extended BCH catalog; no pure-profile omissions under cost caps."""
from pathlib import Path
from fractions import Fraction
from functools import lru_cache
import hashlib,json,time,math
D=Path(__file__).parent;BASE=D.parent.parent;R2=BASE/'qos-nexus-qec-r2'/'extended';OUT=D/'output';OUT.mkdir(exist_ok=True)
N=10_000_000;TARGET=Fraction(1,10**13);S=10**45;CAPS=[88_489_917]
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rat(x):return {'type':'rational','numerator':x.numerator,'denominator':x.denominator}
def ceil(x):return (x.numerator*S+x.denominator-1)//x.denominator
def floor(x):return x.numerator*S//x.denominator
def construct_catalog():
 out=[]
 for m in range(3,10):
  n=2**m-1;roots=set()
  for t in range(1,21):
   x=2*t-1
   for _ in range(m):roots.add(x);x=2*x%n
   if roots&{(-s)%n for s in roots}:break
   k=n-2*len(roots)
   if k>0:out.append((m,t,n,k))
 return out
R2_catalog=[tuple(x)for x in json.loads((R2/'search.json').read_bytes())['codes']]
C=construct_catalog();assert C==R2_catalog and len(C)==37
@lru_cache(maxsize=None)
def powers(n):return S**n
@lru_cache(maxsize=None)
def tail_interval(p,n,t):
 if p==0:return 0,0
 if p==S:return S,S
 r=S-p;term=r**n;low=term
 for k in range(1,t+1):
  a=term*(n-k+1)*p;b=k*r;assert a%b==0;term=a//b;low+=term
 den=powers(n);num=(den-low)*S;assert 0<=num<=den*S
 return num//den,(num+den-1)//den

def row(n,k,qlo,qhi,seq,orders):
 tiles=(N+k-1)//k;cap=k*tiles
 return {'sequence':[list(C[i])for i in seq],'n':n,'k':k,'tiles':tiles,'capacity':cap,'physical':tiles*(2*n-k),'tile_physical':2*n-k,'target_joint_lower_scaled':2*tiles*qlo,'target_joint_upper_scaled':2*tiles*qhi,'capacity_joint_lower_scaled':2*tiles*qlo,'capacity_joint_upper_scaled':2*tiles*qhi,'per_block_lower_scaled':qlo,'per_block_upper_scaled':qhi,'ordered_profiles_represented':orders}

def search(cap):
 p0=(1-Fraction(998,1000)**14)/2;states={(1,1):(floor(p0),ceil(p0),(),1)};records=[];depth=0;good=[];ratio_good=[];all_hash=hashlib.sha256();t0=time.perf_counter_ns();target=int(TARGET*S)
 while states:
  depth+=1;out={};pruned=0;pruned_prefixes=0;trans=0;order_prefixes=0
  for (n,k),(lo,hi,seq,orders)in states.items():
   for i,(m,t,a,b)in enumerate(C):
    nn=n*a;kk=k*b;cost=2*nn-kk
    # Descendant one-tile cost and continuous footprint ratio can only
    # increase. These are exact lower bounds on any whole-tile footprint.
    if cost>cap or N*cost>cap*kk:pruned+=1;pruned_prefixes+=orders;continue
    trans+=1;order_prefixes+=orders
    l=tail_interval(lo,a,t)[0];h=tail_interval(hi,a,t)[1];old=out.get((nn,kk));s=seq+(i,)
    if old is None:out[(nn,kk)]=(l,h,s,orders)
    else:
     ol,oh,os,oo=old
     # Tail monotone; separately minimizing lower/upper over all predecessors
     # brackets the exact optimal pure ordering for this product and depth.
     out[(nn,kk)]=(min(l,ol),min(h,oh),s if h<oh or(h==oh and s<os)else os,oo+orders)
  actual=0;target_states=0;capacity_states=0
  for (n,k),(lo,hi,seq,orders)in sorted(out.items()):
   r=row(n,k,lo,hi,seq,orders);all_hash.update(canonical([depth,n,k,lo,hi,list(seq),orders])+b'\n')
   if r['target_joint_upper_scaled']<=target:ratio_good.append(r)
   if r['physical']<=cap:
    actual+=1
    if r['target_joint_upper_scaled']<=target:target_states+=1
    if r['capacity_joint_upper_scaled']<=target:capacity_states+=1
    good.append(r)
  records.append({'depth':depth,'input_product_states':len(states),'output_product_states':len(out),'actual_transitions':trans,'pruned_transitions':pruned,'represented_ordered_prefixes':order_prefixes,'pruned_ordered_prefixes':pruned_prefixes,'whole_tile_states_within_cap':actual,'target_admitted_states':target_states,'capacity_admitted_states':capacity_states})
  print('cap',cap,'depth',depth,'states',len(out),'trans',trans,'pruned',pruned,'wall_ns',time.perf_counter_ns()-t0,flush=True)
  states=out
 # All feasible homogeneous products exhausted, independent of order length.
 best_error=min(good,key=lambda r:(r['target_joint_upper_scaled'],r['physical'],r['sequence']))
 best_lower=min(good,key=lambda r:(r['target_joint_lower_scaled'],r['physical'],r['sequence']))
 admitted=[x for x in good if x['capacity_joint_upper_scaled']<=target]
 best=min(admitted,key=lambda r:(r['physical'],r['target_joint_upper_scaled'],r['sequence']))if admitted else None
 lower_confirmed_no_target=all(r['target_joint_lower_scaled']>target for r in good)
 lower_confirmed_min=bool(best and all(r['capacity_joint_lower_scaled']>target for r in good if r['physical']<best['physical']))
 # Curves include all whole-tile products, not individual orderings counted as executed.
 pareto=[];v=None
 for r in sorted(good,key=lambda r:(r['physical'],r['target_joint_upper_scaled'],r['sequence'])):
  if v is None or r['target_joint_upper_scaled']<v:pareto.append(r);v=r['target_joint_upper_scaled']
 return {'cap':cap,'depths':records,'product_states_evaluated':len(good),'actual_transitions':sum(a['actual_transitions']for a in records),'represented_ordered_prefixes':sum(a['represented_ordered_prefixes']for a in records),'pruned_ordered_prefixes':sum(a['pruned_ordered_prefixes']for a in records),'state_interval_digest':all_hash.hexdigest(),'best_error_upper':best_error,'lowest_error_lower':best_lower,'target_and_capacity_min_physical':best,'no_target_under_cap_proved_for_exact_tail_recurrence':lower_confirmed_no_target,'minimum_physical_proved_against_lower_bounds':lower_confirmed_min,'ratio_qualified_products':sorted(ratio_good,key=lambda r:(r['physical'],r['target_joint_upper_scaled']))[:20],'physical_error_pareto':pareto,'elapsed_ns':time.perf_counter_ns()-t0}

def main():
 t=time.perf_counter_ns();results=[search(c)for c in CAPS]
 rec={'passed':True,'catalog':C,'catalog_count':len(C),'r2_catalog_source_sha256':sha(R2/'search.py'),'r2_catalog_receipt_sha256':sha(R2/'search.json'),'r2_extended_parent_receipt_sha256':sha(R2/'receipt.json'),'effective_p0':rat((1-Fraction(998,1000)**14)/2),'logical_target':N,'target_joint':rat(TARGET),'rounding_scale':S,'results':results,'tail_cache':{'hits':tail_interval.cache_info().hits,'misses':tail_interval.cache_info().misses,'entries':tail_interval.cache_info().currsize},'elapsed_ns':time.perf_counter_ns()-t,'scope':'whole-block ANY logical bit error tail induction, union over independently tiled aggregate blocks and bases (NOT logical lanes; padded included). Pure homogeneous ordered concatenations of all 37 R2 existing catalog profiles. Exact interval DP by product(n,k), depth; tail monotonicity proves dominance and brackets min exact recurrence. Exact cost lower-bound pruning terminates all possible lengths. No claim unrestricted decoder/code or heterogeneous tile optimality.'}
 (OUT/'search-whole-block.json').write_bytes(canonical(rec));print(json.dumps({k:v for k,v in rec.items()if k!='results'},indent=2),flush=True)
 for r in results:print('CAP',r['cap'],'best',r['target_and_capacity_min_physical'],'no-go',r['no_target_under_cap_proved_for_exact_tail_recurrence'],'minproof',r['minimum_physical_proved_against_lower_bounds'],flush=True)
if __name__=='__main__':main()
