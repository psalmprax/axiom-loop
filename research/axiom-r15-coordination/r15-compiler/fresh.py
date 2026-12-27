import json,time,random,hashlib,sys
from pathlib import Path
from joint_chart import capture,metrics,verify,phase_optimize,affine_blocks,materialize_swaps
from phase_bank import optimize_selective,optimize_bank,rank
from phase_float import optimize_float
from atom_walk import optimize_atoms
from scientia_x.quantum_sparse_phase import _route,_independent
P=Path(__file__).parent

def make():
 r=random.Random(150711);rows=[]
 for n,k,w in ((16,7,6),(32,12,10),(64,20,20),(128,24,32)):
  # Independent fixed-weight parities, identical shape constraints to actual
  # R6 but new seed and no copied target masks.
  ms=[]
  while len(ms)<k:
   m=sum(1<<j for j in r.sample(range(n),w));
   if rank(ms+[m])>len(ms):ms.append(m)
  p={m:r.choice((1,3,5,7)) for m in ms};rows.append({'id':f'fixedweight-{n}','n':n,'family':'fresh_independent','parities':sorted(p.items())})
 for n in (16,32,64):
  # Disjoint 2-wire parity pairs already saturate minimum 2 CX per pair
  # for the exact phase-only circuit and require no chart overlap.
  p={(1<<i)|(1<<(i+1)):r.choice((1,3,5,7)) for i in range(0,n,2)};rows.append({'id':f'disjoint-{n}','n':n,'family':'negative_disjoint','parities':sorted(p.items())})
 for n in (5,6,7):
  # Native mixed phase with random source chart via known exact reversible
  # path then inverse. Control phase terms are not selected by outcomes.
  g=[];ops=[]
  for _ in range(8):
   a,b=r.sample(range(n),2);g.append(('CX',a,b));ops.append(('CX',a,b));op=r.choice(('P8','CZ','CCZ'));g.append((op,r.randrange(n),r.randrange(1,8)) if op=='P8' else (op,*r.sample(range(n),2 if op=='CZ' else 3)))
  g+=ops[::-1];rows.append({'id':f'fresh-native-{n}','n':n,'family':'fresh_native','gates':g})
 (P/'fresh-fixture.json').write_text(json.dumps({'seed':150711,'rows':rows},indent=2)+'\n')

def run():
 rows=[];f=json.load(open(P/'fresh-fixture.json'))['rows']
 for x in f:
  n=x['n'];t=time.perf_counter();source=[tuple(q) for q in x['gates']] if 'gates' in x else list(_route(n,dict(x['parities']).items(),2000000,2000000)[0]);base=source
  # Strong prior R13/R14 analogue: prior shared and independent routes,
  # actual R13 phase chart portfolio, then paid affine-block compaction.
  candidates=[source]
  if 'parities' in x:candidates.append(list(_independent(dict(x['parities']),2000000)))
  if n<=64 or len(source)<1200:
   q,_=phase_optimize(n,source);candidates.append(q)
  # Paid affine block compaction is precisely R13's large-circuit arm.
  q,_=affine_blocks(n,source);q=materialize_swaps(q);candidates.append(q)
  for c in candidates:verify(n,source,c)
  m0=metrics(n,source)
  good=[c for c in candidates if all(metrics(n,c)[z]<=m0[z] for z in ('cx','native','entanglers','depth','t'))];base=min(good,key=lambda c:tuple(metrics(n,c)[z] for z in ('entanglers','t','native','depth')))
  bm=metrics(n,base);best=base;kind='prior live';attempts=[];tb=time.perf_counter()-t;t=time.perf_counter()
  def admit(name,c,r):
   nonlocal best,bm,kind
   m=metrics(n,c);verify(n,source,c);eligible=all(m[z]<=metrics(n,base)[z] for z in ('cx','native','entanglers','depth','t'));attempts.append({'name':name,'metrics':m,'eligible':eligible,'trace':r['trace']})
   if eligible and tuple(m[z] for z in ('entanglers','t','native','depth'))<tuple(bm[z] for z in ('entanglers','t','native','depth')):best,bm,kind=c,m,name
  if x['family']!='fresh_native':
   q,r=optimize_selective(n,base,search=8);admit('selective',q,r)
   # Already minimal CX disjoint controls: still attempt a bounded bank,
   # and never bypass guard; independent shape trials use two pivot orders.
   q,r=optimize_bank(n,base,search=2);admit('bank',q,r)
  else:q,r=optimize_atoms(n,base,beam=128);admit('atom-walk',q,r)
  q,r=optimize_float(n,best);admit('phase-float-after',q,r)
  rows.append({'id':x['id'],'n':n,'family':x['family'],'baseline':metrics(n,base),'selected':bm,'method':kind,'baseline_gates':base,'selected_gates':best,'baseline_s':tb,'candidate_s':time.perf_counter()-t,'certificate':verify(n,source,best),'attempts':attempts});(P/'fresh-receipt.json').write_text(json.dumps({'rows':rows},indent=2)+'\n');print(x['id'],metrics(n,base)['cx'],bm['cx'],metrics(n,base)['depth'],bm['depth'],kind,round(rows[-1]['candidate_s'],2),flush=True)
if __name__=='__main__': {'make':make,'run':run}[sys.argv[1]]()
