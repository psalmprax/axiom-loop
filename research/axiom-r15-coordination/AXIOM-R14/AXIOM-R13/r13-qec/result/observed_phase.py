"""R13 proof-producing observed-syndrome decoder for the frozen 64/12 logical layer.

Uniform post-operation Pauli faults at all active gates and data idles.
Actual adaptive verified-cat extraction from frozen R9 follows the logical layer.
Correction is selected only from the reported syndrome; the dictionary is generated
from the declared circuit, not holdout trajectories. Extra classes are admitted
only outside the frozen radius-two table. Unknown or non-Pauli effects are charged.
"""
from pathlib import Path
from collections import Counter, defaultdict
from fractions import Fraction
import itertools, json, math, sys, random, time, hashlib
HERE=Path(__file__).parent
F=HERE/'frozen'
sys.path.insert(0,str(F))
import temporal_protocol as tp
MASK=(1<<64)-1
SYN=(1<<52)-1
def read(n):return json.loads((F/n).read_text())
def bits(m):
 while m:
  b=m&-m;yield b.bit_length()-1;m^=b
def xorrows(m,rows):return tp.xx(rows[i] for i in bits(m))
def sig(m,rows):return sum(tp.parity(m,r)<<i for i,r in enumerate(rows))
def data():
 return tp.Code(F/'selected-code-receipt.json',F/'check-basis.json')
def schedule(gates,mode='asap'):
 n=len(gates)
 if mode=='serial':return [[g] for g in gates]
 ready=[0]*64;times=[0]*n
 if mode=='asap':
  for i,(op,a,b) in enumerate(gates):
   qs=[a,b] if op=='CX' else [a];t=max(ready[q] for q in qs);times[i]=t
   for q in qs:ready[q]=t+1
 elif mode=='alap':
  for i in range(n-1,-1,-1):
   op,a,b=gates[i];qs=[a,b] if op=='CX' else [a];t=max(ready[q] for q in qs);times[i]=t
   for q in qs:ready[q]=t+1
  d=max(times);times=[d-t for t in times]
 else:raise ValueError(mode)
 L=[[] for _ in range(max(times)+1)]
 for t,g in zip(times,gates):L[t].append(g)
 # Local wire trajectory is identical. No new dependencies/commutation assumption.
 for q in range(64):
  old=[g for g in gates if g[1]==q or g[0]=='CX' and g[2]==q]
  new=[g for l in L for g in l if g[1]==q or g[0]=='CX' and g[2]==q]
  assert old==new
 return L
def canonical(gates,c):
 rows=[1<<i for i in range(64)];ph=[]
 for op,a,b in gates:
  if op=='CX':rows[b]^=rows[a]
  else:
   assert sig(rows[a],c.sx)==0
   ph.append((sig(rows[a],c.lx),b))
 assert rows==[1<<i for i in range(64)]
 return ph
def signatures(layers,c):
 gates=[g for l in layers for g in l]; ph=canonical(gates,c)
 lookup={};r=0
 for t,layer in enumerate(layers):
  for j,(op,a,b) in enumerate(layer):
   if op=='P8':lookup[t,j]=r;r+=1
 rx=[1<<i for i in range(64)];rz=rx[:];touch=[0]*64
 records=[]
 for t in range(len(layers)-1,-1,-1):
  l=layers[t];occ=set()
  for j,(op,a,b) in enumerate(l):
   qs=(a,b) if op=='CX' else (a,)
   assert not occ.intersection(qs);occ.update(qs)
   for f in range(1,16 if op=='CX' else 4):
    x=z=tch=0
    for i,q in enumerate(qs):
     p=f>>(i*2)&3
     if p&1:x^=rx[q];tch^=touch[q]
     if p&2:z^=rz[q]
    records.append(((t,op,*qs),f,x,z,tch))
  for q in set(range(64))-occ:
   for f in range(1,4):
    records.append(((t,'idle',q),f,rx[q] if f&1 else 0,rz[q] if f&2 else 0,touch[q] if f&1 else 0))
  for j,(op,a,b) in reversed(list(enumerate(l))):
   if op=='CX':rx[a]^=rx[b];touch[a]^=touch[b];rz[b]^=rz[a]
   else:touch[a]^=1<<lookup[t,j]
 assert len(records)==sum(15*sum(g[0]=='CX' for g in l)+3*(64-2*sum(g[0]=='CX' for g in l)) for l in layers)
 return ph,records
def poly_for(tch,ph):
 """Exact relative phase expansion of XOR, degree≤2 modulo 8."""
 poly=defaultdict(int)
 for j in bits(tch):
  m,a=ph[j];cc=-2*a
  q=list(bits(m))
  for i in q:poly[1<<i]+=cc
  for i,j in itertools.combinations(q,2):poly[(1<<i)|(1<<j)]-=2*cc
 return tuple(sorted((m,v%8) for m,v in poly.items() if v%8))
def effective(record,c,ph,cache):
 loc,f,x,z,tch=record;lab=c.label(x,z)
 poly=cache.get(tch)
 if poly is None:poly=cache[tch]=poly_for(tch,ph)
 # If all coefficients are Pauli Z (4*logical bit), combine physical
 # logical-Z representative. Non-Pauli terms cannot be removed by any Pauli.
 if any(m.bit_count()!=1 or a!=4 for m,a in poly):return lab&SYN,None,None
 lz=tp.xx(m for m,a in poly);z2=z^xorrows(lz,c.lz)
 return lab&SYN,c.label(x,z2),(x,z2)
def weight(record):return 1 if record[0][1]=='CX' else 5
def fit(records,ph,c):
 counts=defaultdict(Counter);rep={};cache={}
 for r in records:
  s,lab,pauli=effective(r,c,ph,cache)
  if lab is None:continue
  counts[s][lab]+=weight(r)
  if lab not in rep or (pauli[0]|pauli[1]).bit_count()<(rep[lab][0]|rep[lab][1]).bit_count():rep[lab]=pauli
 corr=dict(c.corrections)
 for s,opts in counts.items():
  if s in corr:continue
  lab=max(opts,key=lambda x:(opts[x],-(rep[x][0]|rep[x][1]).bit_count(),-x))
  corr[s]=rep[lab]
 return corr,counts,cache
def classify(records,ph,c,corr,cache):
 hist=Counter();whist=Counter();kind=defaultdict(Counter)
 for r in records:
  s,lab,p=effective(r,c,ph,cache);pair=corr.get(s)
  if pair is None:category='abstain'
  elif lab is None:category='non_Pauli_logical'
  elif lab!=c.label(*pair):category='wrong_Pauli_logical'
  else:category='exact'
  hist[category]+=1;whist[category]+=weight(r);kind[r[0][1]][category]+=1
 return {'events':dict(hist),'weighted_events_15':dict(whist),'by_kind':{k:dict(v) for k,v in kind.items()},'single_fault_equivalent_failure_locations':sum(Fraction(v,15) for k,v in whist.items() if k!='exact')}
def independent_apply(layers,r,w,correction):
 """Literal computational-basis trajectory; includes all physical phases."""
 loc,f,*_=r;x=w;e=0
 for t,l in enumerate(layers):
  for op,a,b in l:
   if op=='CX':x^=((x>>a)&1)<<b
   else:e=(e+b*((x>>a)&1))%8
  if t==loc[0]:
   for i,q in enumerate(loc[2:]):
    p=f>>(i*2)&3
    if p&2:e=(e+4*((x>>q)&1))%8
    if p&1:x^=1<<q
 a,b=correction;e=(e+4*tp.parity(x,b))%8;x^=a
 return x,e
def check_direct(layers,records,ph,c,corr,seed):
 rng=random.Random(seed);seen=Counter();cache={}
 # Independently replay all kinds; exact relative arbitrary superposition
 # certified by polynomial and sampled here by direct physical trajectories.
 for r in rng.sample(records,min(200,len(records))):
  s,lab,pauli=effective(r,c,ph,cache);p=corr.get(s)
  if p is None:continue
  x,z=r[2:4];pp=poly_for(r[4],ph)
  a,b=p
  y0,e0=independent_apply(layers,r,0,p)
  for _ in range(6):
   t=rng.randrange(4096);v=xorrows(t,c.lx)^xorrows(rng.randrange(1<<20),c.sx)
   y,e=independent_apply(layers,r,v,p)
   ide=sum(a*tp.parity(t,m) for m,a in ph)%8
   pred=(sum(a for m,a in pp if t&m==m)+4*tp.parity(v,z^b))%8
   assert y==v^x^a and y0==x^a
   assert (e-e0-ide)%8==pred
  seen[r[0][1]]+=1
 return dict(seen)
def blocks(c):
 opt=read('optimized-flags.json');m={x['weight']:x['selected_masks'] for x in opt['rows']}
 part=next(x['partition'] for x in read('schedule-search.json')['results'] if x['group']==8)
 return tp.schedule(c,8,m,part)
def physical_replay(layers,records,ph,c,corr,B,seed):
 rng=random.Random(seed);counts=Counter();cache={};orig=c.corrections;c.corrections=corr
 try:
  # Select stratified physical operation faults, including extended dictionary,
  # unresolved observations and invisible logical consequences.
  buckets=defaultdict(list)
  for r in records:
   s,lab,p=effective(r,c,ph,cache);pair=corr.get(s)
   category='new_exact' if s not in orig and pair is not None and lab==c.label(*pair) else 'old_exact' if pair is not None and lab==c.label(*pair) else 'abstain' if pair is None else 'logical'
   buckets[category].append(r)
  for cat,rs in buckets.items():
   for r in rng.sample(rs,min(24,len(rs))):
    s,lab,p=effective(r,c,ph,cache);pair=corr.get(s)
    out=tp.run(c,B,r[2:4],{})
    assert out['aborted']==(pair is None)
    if pair is not None:
     assert out['rounds']==3 and [int(v) for v in out['history']]==[s]*3
     assert tuple(map(int,out['correction']))==pair
     # The inherited residual label is bare Pauli; compare full phase
     # class, not hidden syndrome or bare label, to classify logical gate.
     assert out['residual_label']==str(c.label(r[2]^pair[0],r[3]^pair[1]))
    counts[cat]+=1
  for _ in range(48):
   # Idle, readout, prep, H, CX/CZ faults, actual observed adaptive extraction.
   plan=tp.plan_random(B,rng,1);out=tp.run(c,B,(0,0),plan)
   assert not out['aborted'] and out['radius2']
   counts['extraction_only_contained']+=1;counts['extraction_fired']+=out['fired']
  # With a single extraction fault, any syndrome admitted from a clean report
  # comes from a weight≤1 physical Pauli class, which remains frozen.
  return dict(counts)
 finally:c.corrections=orig
def report():
 c=data();B=blocks(c);ts=sorted((r['logical_mask'],r['exponent']) for r in read('results.json')['targets'])
 source=read('code.json')['code'];assert tuple(map(int,source['lx']))==tuple(c.lx) and tuple(map(int,source['lz']))==tuple(c.lz)
 arms={'R11_shared':read('circuits.json')['minimum_shared'],'R12_private_chart':read('chart-circuit.json'),'R12_anchor_chain':read('chain-circuit.json'),'R12_risk_local':read('selected-circuit.json')}
 out={'scope':__doc__,'input':'clean encoded data; one fault in entire logical layer or extraction/recovery, arbitrary logical superposition; no arbitrary multi-body/leakage/coherent noise','arms':{}}
 results=[]
 for name,g in arms.items():
  for mode in ('asap','alap'):
   start=time.monotonic();L=schedule(g,mode)
   ph,rs=signatures(L,c);assert sorted(ph)==ts
   corr,counts,cache=fit(rs,ph,c);prior=classify(rs,ph,c,c.corrections,cache);new=classify(rs,ph,c,corr,cache)
   locs=Counter(r[0][1] for r in rs);Lcount=sum(locs[k]//(15 if k=='CX' else 3) for k in locs)
   key=f'{name}:{mode}'
   info={'CX':locs['CX']//15,'P8':locs['P8']//3,'idle':locs['idle']//3,'ticks':len(L),'locations':Lcount,'variants':len(rs),'old':prior,'new':new,'new_syndromes':len(corr)-len(c.corrections),'direct_trajectory_checks':check_direct(L,rs,ph,c,corr,202701131),'seconds':time.monotonic()-start}
   for arm in (prior,new):arm['single_fault_equivalent_failure_locations']=float(arm['single_fault_equivalent_failure_locations'])
   out['arms'][key]=info;results.append((new['single_fault_equivalent_failure_locations'],Lcount,key,L,ph,rs,corr))
   print(key,info['ticks'],info['locations'],info['new_syndromes'],prior['single_fault_equivalent_failure_locations'],new['single_fault_equivalent_failure_locations'],flush=True)
 # Freeze cheapest based on exact model, not sampled outcomes.
 selected=min(results,key=lambda v:v[:3]);coef,n,name,L,ph,rs,corr=selected
 out['selected']=name
 out['physical_replay']=physical_replay(L,rs,ph,c,corr,B,202701132)
 # Indistinguishability witness: clean/no correction and a Z fault after P8.
 # It must yield zero syndrome and a nonzero logical error, invisible to
 # all stabilizer measurements, including noisy ones under same subsequent faults.
 cache={}
 w=next(r for r in rs if r[0][1]=='P8' and r[1]==2 and effective(r,c,ph,cache)[0]==0 and effective(r,c,ph,cache)[1]!=0)
 s,lab,p=effective(w,c,ph,cache);clean=tp.run(c,B,(0,0),{});fault=tp.run(c,B,w[2:4],{})
 assert clean['history']==fault['history']==['0']*3 and clean['correction']==fault['correction']==['0','0']
 # Witness on logical basis.
 y0,e0=independent_apply(L,w,0,(0,0));t=next(t for t in range(1,4096) if 4*tp.parity(xorrows(t,c.lx),p[1])%8)
 v=xorrows(t,c.lx);y,e=independent_apply(L,w,v,(0,0));ide=sum(a*tp.parity(t,m) for m,a in ph)%8
 assert (e-e0-ide)%8==4
 out['invisible_fault_witness']={'location':w[0],'pauli_branch':w[1],'fault_x':str(w[2]),'fault_z':str(w[3]),'logical_label':str(lab),'observations':clean['history'],'witness_logical_basis':t,'relative_phase_mod8':4,'meaning':'Same observed extraction record as clean; logical sign differs. No stabilizer-syndrome-only decoder can correct both.'}
 # Under <=1 fault max 5 rounds: >=4 clean split into <=2 segments,
 # may be 2+2, not enough! Six rounds -> >=5 clean, one >=3.
 # R9 general cap9 is simpler conservative. Include 2 flagged prep retries,
 # recovery 64 physical sites and reset/idle upper from R9 schedule.
 N=next(x['selected']['worst_locations'] for x in read('schedule-search.json')['results'] if x['group']==8)
 out['extraction_worst_locations']=N
 # For bounded model comparisons use same independent p per executed location.
 # Upper any>=2 by union bound on padded adaptive opportunities; lower single
 # failing branches plus no other location faults. At the second event, schedule
 # may branch; pad to fixed upper N, count all fault indicators independent.
 for p in (1e-9,1e-8,1e-7):
  for key,info in out['arms'].items():
   m=info['locations']+N
   for kind in ('old','new'):
    a=info[kind]['single_fault_equivalent_failure_locations']
    info[kind].setdefault('bounds',{})[str(p)]={'lower':a*p*(1-p)**(m-1),'upper':min(1,a*p+math.comb(m,2)*p*p),'max_locations':m}
 out['decoder_locked_radius2_syndromes']=len(c.corrections)
 (HERE/'selected-decoder.json').write_text(json.dumps({str(s):[str(x),str(z)] for s,(x,z) in corr.items() if s not in c.corrections},sort_keys=True,separators=(',',':'))+'\n')
 (HERE/'selected-schedule.json').write_text(json.dumps(L,separators=(',',':'))+'\n')
 (HERE/'receipt.json').write_text(json.dumps(out,indent=2)+'\n')
 return out
if __name__=='__main__':report()
