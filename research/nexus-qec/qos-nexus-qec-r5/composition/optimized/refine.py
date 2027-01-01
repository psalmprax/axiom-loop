"""Exact local mixed packing Pareto refinement, no global mixed optimality."""
from fractions import Fraction as F
import json,math,hashlib,copy
from pathlib import Path
D=Path(__file__).parent
def read(n):return json.loads(Path(n).read_text())
def rat(q):return {'numerator':q.numerator,'denominator':q.denominator}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=read(D/'certificate.json');old=read(D.parent/'receipt.json');goal=F(**old['joint_upper'])
fixed=[];single={}
for r in c['tiles']:
 if len(r['components'])==1:single[r['components'][0]['t']]=r
 else:fixed.append(r)
assert set(single)=={18,19,22} and len(fixed)==4
k0=sum(r['capacity']for r in fixed);inner0=sum(r['inner_blocks']for r in fixed)
q0=sum(sum(F(**v)for v in r['basis_upper'].values())for r in fixed)
assert all(r['inner_blocks']==2047 for r in single.values())
start=math.ceil((10_000_000-k0)/max(r['capacity']for r in single.values()))
assert start==202
proof=[];best=None
for n in range(start,210):
 candidates=0;feasible=0;winner=None
 for a in range(n+1):
  for b in range(n-a+1):
   counts=dict(zip(sorted(single),[a,b,n-a-b]));candidates+=1
   k=k0+sum(single[t]['capacity']*v for t,v in counts.items())
   q=q0+sum(sum(F(**u)for u in single[t]['basis_upper'].values())*v for t,v in counts.items())
   if k>=10_000_000 and q<=goal:
    feasible+=1
    if winner is None or(q,k,tuple(counts.values()))<winner[:3]:winner=(q,k,tuple(counts.values()),counts)
 proof.append({'single_tile_count':n,'compositions_tested':candidates,'feasible_both_targets':feasible})
 if winner:best=winner;break
assert best is not None
rows=[]
for t,count in best[3].items():rows.extend(copy.deepcopy(single[t])for i in range(count))
rows.extend(copy.deepcopy(fixed))
remain=10_000_000
for r in rows:r['target_logical']=min(remain,r['capacity']);remain-=r['target_logical']
assert remain==0
blocks=sum(r['inner_blocks']for r in rows);k=sum(r['capacity']for r in rows)
basis={b:sum(F(**r['basis_upper'][b])for r in rows)for b in 'xz'};joint=sum(basis.values());assert joint==best[0] and k==best[1] and joint<=goal
result={'passed':True,'campaign_id':c['campaign_id'],'scope':c['scope'],'source_optimized_certificate_sha256':sha(D/'certificate.json'),'prior_unoptimized_receipt_sha256':sha(D.parent/'receipt.json'),'restricted_exact_packing_scope':'4 fixed multi-level tiles plus counts of 3 actual 2047 single-level profiles t18,t19,t22 only. Capacity excludes counts<202. Exhaustively enumerate each coefficient vector once for counts202..204. No global optimum.','proof':proof,'selected_single_counts':best[3],'tiles':rows,'logical_capacity':k,'target_logical':10_000_000,'inner_blocks':blocks,'physical_inner_slots':blocks*337,'unpriced_outer_encoding_checks':blocks-k,'upper_by_basis':{b:rat(v)for b,v in basis.items()},'joint_upper':rat(joint),'old_reference_joint_upper':rat(goal),'inner_location_counts_per_basis':{k:v*blocks for k,v in c['inner_pins']['x']['noise_locations'].items()if k!='ticks'}}
(D/'refined-certificate.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')));print('proof',proof,'counts',best[3],'slots',blocks*337,'joint',float(joint),flush=True)
