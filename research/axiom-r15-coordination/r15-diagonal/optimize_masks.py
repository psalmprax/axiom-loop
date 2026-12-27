"""Coordinate-aware Z representative choice for the low-locality phase layer."""
import json,random,itertools
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parents[1]
F=R/'AXIOM-R14/r14-qec/result/frozen'
code=json.loads((F/'code.json').read_text())['code'];sx=list(map(int,code['sx']));sz=list(map(int,code['sz']));lx=list(map(int,code['lx']))
targets=json.loads((F/'results.json').read_text())['targets']
def bits(m):
 while m:
  b=m&-m;m^=b;yield b.bit_length()-1
def expand(mask,a):
 q=list(bits(mask));return {p:a*(-2)**(k-1)%8 for k in (1,2,3) if a*(-2)**(k-1)%8 for p in itertools.combinations(q,k)}
def cost(q,a):
 if not a:return 0
 if len(q)==1:return 1
 if len(q)==2:return 1 if a==4 else 5
 return 13 # 6 CX + 7 P8, all paid
def validate(t,m):
 assert all((m&a).bit_count()%2==0 for a in sx)
 assert sum(((m&a).bit_count()%2)<<j for j,a in enumerate(lx))==t['logical_mask']
base=[t['mask'] for t in targets]
stabs=[0]+sz+[a^b for a,b in itertools.combinations(sz,2)]
# Independent logical generator chart (combine min single reps).
chart=[]
for t in targets:
 a=0
 for i in bits(t['logical_mask']):a^=base[i]
 chart.append(a)
def stats(terms):
 return {'weighted_local_elementary':sum(cost(q,a) for q,a in terms.items()),'local_counts':{str(k):sum(len(q)==k and bool(a) for q,a in terms.items()) for k in (1,2,3)},'cx_equiv':sum((6 if len(q)==3 else 1 if len(q)==2 and a==4 else 2 if len(q)==2 else 0) for q,a in terms.items() if a)}
def merge(masks):
 d={}
 for t,m in zip(targets,masks):
  for q,v in expand(m,t['exponent']).items():d[q]=(d.get(q,0)+v)%8
 return {q:v for q,v in d.items() if v}
extra={}
for radius in (4,5):
 for line in (R/f'r15-diagonal/mitm-alternatives-{radius}.txt').read_text().splitlines():
  a,w,h,n,*v=map(int,line.split());assert len(v)==n;extra[a>>20]=v
assert len(extra)==78
all_candidates=[]
for t,m,c in zip(targets,base,chart):
 # Keep measured candidates near min support; add consistent charts as alternative.
 cand={m,c,t['original_mask'],*extra[t['logical_mask']]}
 for o in stabs:
  for a in (m,c):
   q=a^o
   if q.bit_count()<=t['weight']+2:cand.add(q)
 for q in cand:validate(t,q)
 all_candidates.append([(q,expand(q,t['exponent'])) for q in sorted(cand)])
rng=random.Random(2861930);best=(None,None,None)
bench=[]
for name,initial in [('independent_min',base),('consistent_chart',chart),('original',[t['original_mask'] for t in targets]),('prior_coordinate',[t['mask'] for t in json.loads((R/'r15-diagonal/optimized-masks-initial.json').read_text())['selected_targets']])]:
 masks=initial[:];terms=merge(masks);initialstats=stats(terms)
 for it in range(5):
  order=list(range(78));rng.shuffle(order)
  for i in order:
   old=expand(masks[i],targets[i]['exponent'])
   for q,v in old.items():terms[q]=(terms.get(q,0)-v)%8
   def delta(e):return sum(cost(q,(terms.get(q,0)+v)%8)-cost(q,terms.get(q,0)) for q,v in e.items())
   chosen,new=min(all_candidates[i],key=lambda q:(delta(q[1]),q[0].bit_count(),q[0]))
   # incumbent retained if candidate is no better; all candidates exact.
   if delta(old)<=delta(new):chosen,new=masks[i],old
   masks[i]=chosen
   for q,v in new.items():terms[q]=(terms.get(q,0)+v)%8
  terms={q:v for q,v in terms.items() if v}
 assert terms==merge(masks)
 final=stats(terms);bench.append({'start':name,'baseline':initialstats,'optimized':final})
 if best[0] is None or final['weighted_local_elementary']<best[0]:best=(final['weighted_local_elementary'],masks,final)
selected=[{**t,'mask':m,'weight':m.bit_count()} for t,m in zip(targets,best[1])]
out={'candidate_count':sum(len(z) for z in all_candidates),'benchmarks':bench,'best':best[2],'selected_targets':selected,'scope':'coordinate descent over exact Z stabilizer equivalence, not global optimum; objective counts elementary gates via 6 CX CCZ decomposition, not physical runtime'}
(R/'r15-diagonal/optimized-masks.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='selected_targets'},indent=2))
