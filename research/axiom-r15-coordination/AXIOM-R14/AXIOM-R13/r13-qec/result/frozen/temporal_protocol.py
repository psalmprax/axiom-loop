"""Compositional at-most-two-total-fault CSS EC using certified verified cats.

Each local check uses one cat per data coupling and sparse-plus even parity
flags before touching data. Accepted local spread at most number of local faults
modulo measured stabilizer, verified by separate exhaustive all-boundary census.
Observed-only protocol selects first full syndrome reported three times
(not necessarily consecutive); <=2 faulty rounds implies at least one clean
round among the three. Nine rounds suffice by pigeonhole (<=3 clean syndrome segments). Correction is exact lookup for
weight<=2 Pauli quotient. Verify retry before data coupling; max two retries
per batch; no physical terminal-syndrome oracle in decoder.
"""
from __future__ import annotations
import argparse,collections,functools,operator,itertools,json,math,random,time,hashlib
from pathlib import Path
from local_twofault import build
MASK=(1<<64)-1
def xx(xs):return functools.reduce(operator.xor,xs,0)
def parity(a,b):return (a&b).bit_count()&1
class Code:
 def __init__(self,source,basis):
  d=json.loads(Path(source).read_text())['best']['code'];b=json.loads(Path(basis).read_text())['proof']
  self.sx=list(map(int,b['X']['new_basis']));self.sz=list(map(int,b['Z']['new_basis']));self.lx=list(map(int,d['lx']));self.lz=list(map(int,d['lz']))
  self.xcols=[self.raw_label(1<<q,0) for q in range(64)];self.zcols=[self.raw_label(0,1<<q) for q in range(64)]
  self.q={0:(0,0)};self.corrections={0:(0,0)}
  self.inputs=[(0,0)]
  for w in (1,2):
   for sites in itertools.combinations(range(64),w):
    for ps in itertools.product((1,2,3),repeat=w):
     x=sum(1<<q for q,p in zip(sites,ps) if p&1);z=sum(1<<q for q,p in zip(sites,ps) if p&2)
     lab=self.label(x,z);s=lab&((1<<52)-1)
     assert s not in self.corrections or self.label(*self.corrections[s])==lab,'nontrivial radius2 ambiguity'
     self.corrections[s]=(x,z);self.q[lab]=(x,z);self.inputs.append((x,z))
 def raw_label(self,x,z):
  return (sum(parity(z,m)<<i for i,m in enumerate(self.sx))|sum(parity(x,m)<<(20+i) for i,m in enumerate(self.sz))|
          sum(parity(x,m)<<(52+i) for i,m in enumerate(self.lz))|sum(parity(z,m)<<(64+i) for i,m in enumerate(self.lx)))
 def label(self,x,z):
  out=0
  while x:q=(x&-x).bit_length()-1;out^=self.xcols[q];x&=x-1
  while z:q=(z&-z).bit_length()-1;out^=self.zcols[q];z&=z-1
  return out

class Block:
 def __init__(self,rows,axis,offset,scheme='plus',optimized=None,output_indices=None):
  self.rows=rows;self.axis=axis;self.offset=offset;self.output_indices=list(range(offset,offset+len(rows))) if output_indices is None else list(output_indices);cursor=64;flagcur=0;prep=[];cats=[];data=[];nops=0
  for i,mask in enumerate(rows):
   sites=[q for q in range(64) if mask>>q&1];w=len(sites);L,n,F=build(w,axis,scheme,1,optimized.get(w) if optimized else None)
   mapping={j:q for j,q in enumerate(sites)}
   for j in range(w,n):mapping[j]=cursor;cursor+=1
   cat=[mapping[j] for j in range(w,2*w)];cats.append(cat);data.append(sites)
   # local last two layers are data coupling and X parity report
   for idx,layer in enumerate(L[:-2]):
    while len(prep)<=idx:prep.append([])
    for op,*vv in layer:
     if op in ('MX','MZ'):prep[idx].append((op,mapping[vv[0]],flagcur+vv[1]))
     else:prep[idx].append((op,*(mapping[q] for q in vv)))
   flagcur+=F
  self.prep=prep;self.flags=flagcur;self.n=cursor
  buckets=collections.defaultdict(list)
  for cat,ss in zip(cats,data):
   for a,q in zip(cat,ss):buckets[q].append((a,q))
  coupling=[]
  while any(buckets.values()):coupling.append([('CX' if axis=='X' else 'CZ',*v.pop(0)) for v in buckets.values() if v])
  coupling.append([('MX',q,i) for i,c in enumerate(cats) for q in c])
  self.coupling=coupling
  self.prep_locs,self.prep_idles=self.loclist(self.prep,set(range(64)))
  alive=set(range(64))|{q[0] for l in self.prep for op,*q in l if op=='P0'}-{q[0] for l in self.prep for op,*q in l if op in ('MX','MZ')}
  self.coupling_locs,self.coupling_idles=self.loclist(self.coupling,alive)
 @staticmethod
 def loclist(layers,alive):
  alive=set(alive);all_locs=[];idle=[]
  for l,layer in enumerate(layers):
   for op,*v in layer:
    if op=='P0':alive.add(v[0])
   occupied=[q for op,*v in layer for q in (v[:1] if op in ('MX','MZ') else v)]
   assert len(set(occupied))==len(occupied),'conflict'
   idles=sorted(alive-set(occupied));idle.append(idles)
   for q in idles:all_locs.append((l,'idle',q))
   for op,*v in layer:
    if op in ('MX','MZ'):all_locs.append((l,'readout',v[0]));alive.remove(v[0])
    elif op in ('CX','CZ'):all_locs.append((l,'two',*v))
    else:all_locs.append((l,'prep' if op=='P0' else 'single',v[0]))
  return all_locs,idle
 def resource(self):
  return {'prep_layers':len(self.prep),'coupling_layers':len(self.coupling),'prep_locations':len(self.prep_locs),'coupling_locations':len(self.coupling_locs),'CNOT_CZ':sum(1 for l in self.prep+self.coupling for op,*v in l if op in ('CX','CZ')),'ancillas':self.n-64,'checks':len(self.rows),'flags':self.flags}
def schedule(code,group,optimized=None,partition=None):
 out=[]
 for a,rows,off in [('X',code.sx,0),('Z',code.sz,20)]:
  if partition is None:
   for i in range(0,len(rows),group):out.append(Block(rows[i:i+group],a,off+i,optimized=optimized))
  else:
   p=partition[a];assert sorted(i for g in p for i in g)==list(range(len(rows)))
   for g in p:out.append(Block([rows[i] for i in g],a,off,optimized=optimized,output_indices=[off+i for i in g]))
 return out

def inject(x,z,loc,p):
 _,kind,*qs=loc
 if kind=='two':
  i,j=divmod(p,4);a,b=qs;x^=((i&1)<<a)|((j&1)<<b);z^=((i>>1)<<a)|((j>>1)<<b)
 else:
  q=qs[0];x^=(p&1)<<q;z^=(p>>1)<<q
 return x,z

def simulate_stage(x,z,block,phase,faults):
 layers=block.prep if phase=='prep' else block.coupling
 locs=block.prep_locs if phase=='prep' else block.coupling_locs
 lookup=collections.defaultdict(list)
 for loc,p in faults:assert loc in locs;lookup[loc[0]].append((loc,p))
 obs=0
 for i,layer in enumerate(layers):
  locmap={loc:val for loc,val in lookup[i]}
  # Distinct fault locations. Data idle event after this layer.
  for op,*v in layer:
   a=v[0]
   if op=='P0':x&=~(1<<a);z&=~(1<<a);loc=(i,'prep',a)
   elif op=='H':
    if (x>>a^z>>a)&1:x^=1<<a;z^=1<<a
    loc=(i,'single',a)
   elif op=='CX':
    b=v[1]
    if x>>a&1:x^=1<<b
    if z>>b&1:z^=1<<a
    loc=(i,'two',a,b)
   elif op=='CZ':
    b=v[1]
    if x>>a&1:z^=1<<b
    if x>>b&1:z^=1<<a
    loc=(i,'two',a,b)
   elif op in ('MX','MZ'):
    loc=(i,'readout',a)
    flip=((z if op=='MX' else x)>>a)&1
    if loc in locmap:flip^=1;locmap.pop(loc)
    obs^=flip<<v[1];x&=~(1<<a);z&=~(1<<a)
   if loc in locmap:x,z=inject(x,z,loc,locmap.pop(loc))
  for loc,p in locmap.items():assert loc[1]=='idle';x,z=inject(x,z,loc,p)
 return x,z,obs

def run(code,blocks,initial,fault_plan,recovery_fault=None,max_rounds=9,policy='any3'):
 x,z=initial;history=[];fired=[];retries=0;counts=collections.Counter()
 for rnd in range(max_rounds):
  obs=0
  for j,b in enumerate(blocks):
   for attempt in range(3):
    key=(rnd,j,attempt,'prep');f=fault_plan.get(key,[]);fired.extend((key,loc,p) for loc,p in f)
    x,z,flag=simulate_stage(x,z,b,'prep',f)
    if flag:
     retries+=1;x&=MASK;z&=MASK;continue
    key=(rnd,j,attempt,'coupling');f=fault_plan.get(key,[]);fired.extend((key,loc,p) for loc,p in f)
    x,z,o=simulate_stage(x,z,b,'coupling',f);obs|=sum(((o>>i)&1)<<q for i,q in enumerate(b.output_indices))
    assert not (x|z)>>64
    break
   else:return {'aborted':True,'fired':len(fired),'retries':retries,'history':history}
  history.append(obs);counts[obs]+=1
  if (counts[obs]>=3 if policy=='any3' else len(history)>=3 and len(set(history[-3:]))==1):
   if obs not in code.corrections:return {'aborted':True,'fired':len(fired),'retries':retries,'history':history}
   a,b=code.corrections[obs];x^=a;z^=b
   if recovery_fault is not None:
    q,p=recovery_fault
    if (a|b)>>q&1:
     x^=(p&1)<<q;z^=(p>>1)<<q;fired.append(('recovery',q,p))
   label=code.label(x,z)
   return {'aborted':False,'fired':len(fired),'retries':retries,'history':[str(h) for h in history],'residual_label':str(label),'radius2':label in code.q,'restored':label==0,'rounds':rnd+1,'correction':[str(a),str(b)]}
 return {'aborted':True,'fired':len(fired),'retries':retries,'history':history}

def branch(loc,rng):return rng.randrange(1,16 if loc[1]=='two' else 2 if loc[1]=='readout' else 4)
def plan_random(blocks,rng,count):
 pool=[(j,phase,l) for j,b in enumerate(blocks) for phase,ls in [('prep',b.prep_locs),('coupling',b.coupling_locs)] for l in ls]
 plan=collections.defaultdict(list);used=set()
 while len(used)<count:
  j,ph,l=rng.choice(pool);key=(rng.randrange(3),j,0,ph);k=(key,l)
  if k in used:continue
  used.add(k);plan[key].append((l,branch(l,rng)))
 return plan

def main(source,basis,out,group=8,flagfile=None):
 opt=json.loads(Path(flagfile).read_text()) if flagfile else None
 optimized={x['weight']:x['selected_masks'] for x in opt['rows']} if opt else None
 code=Code(source,basis);blocks=schedule(code,group,optimized)
 r={'scope':__doc__,'radius2_dictionary_inputs':len(code.inputs),'radius2_quotient_classes':len(code.q),'radius2_syndromes':len(code.corrections),'group_checks':group,'optimized_flags':bool(opt),'block_resources':[b.resource() for b in blocks]}
 r['base_round']={k:sum(b.resource()[k] for b in blocks) for k in ('prep_layers','coupling_layers','prep_locations','coupling_locations','CNOT_CZ','flags')}
 r['base_round']['peak_ancillas']=max(b.n-64 for b in blocks)
 # Worst nine rounds, <=two rejected batches under <=2 fault contract.
 # Include up to two worst prep blocks and one discarded-ancilla/reset tick.
 r['contract_max_locations']=9*(r['base_round']['prep_locations']+r['base_round']['coupling_locations'])+2*max(b.resource()['prep_locations']+b.resource()['ancillas']+64 for b in blocks)+64
 rng=random.Random(926202);stats={};t=time.monotonic()
 for name,num,inputs,faults in [('two_input_clean',48,2,0),('single_input_single_fault',96,1,1),('two_circuit_faults',256,0,2),('one_circuit_fault',96,0,1)]:
  counts=collections.Counter();maxr=0;sum_rounds=[0,0];fewer=0
  for i in range(num):
   initial=rng.choice(code.inputs[193:]) if inputs==2 else rng.choice(code.inputs[1:193]) if inputs==1 else (0,0)
   plan=plan_random(blocks,rng,faults)
   res=run(code,blocks,initial,plan)
   assert not res['aborted'] and res['radius2'],(name,i,res)
   old=run(code,blocks,initial,plan,policy='consecutive3')
   assert not old['aborted'] and old['radius2'] and res['rounds']<=old['rounds']
   sum_rounds[0]+=old['rounds'];sum_rounds[1]+=res['rounds'];fewer+=res['rounds']<old['rounds']
   if faults==0:assert res['restored']
   counts['restored']+=res['restored'];counts['radius2']+=res['radius2'];counts['two_fired']+=res['fired']==2;counts['one_fired']+=res['fired']==1;counts['retries_total']+=res['retries'];maxr=max(maxr,res['rounds'])
  stats[name]={'cases':num,'counts':dict(counts),'maximum_rounds':maxr,'paired_consecutive_rounds':sum_rounds[0],'paired_any3_rounds':sum_rounds[1],'any3_strictly_fewer_rounds':fewer}
  print(name,stats[name],flush=True)
 # Construct actual forced retry case: locate a preverification fault with
 # nonzero flag then inject a separate data/ancilla fault during retry.
 triggered=[]
 for j,b in enumerate(blocks):
  for loc in b.prep_locs:
   if loc[1] not in ('two','prep','single','readout'):continue
   p=branch(loc,rng)
   _,_,flag=simulate_stage(0,0,b,'prep',[(loc,p)])
   if flag:triggered.append((j,loc,p));break
 assert triggered
 counts=collections.Counter()
 for _ in range(96):
  j,l,p=rng.choice(triggered);b=blocks[j];l2=rng.choice(b.prep_locs);p2=branch(l2,rng)
  res=run(code,blocks,(0,0),{(0,j,0,'prep'):[(l,p)],(0,j,1,'prep'):[(l2,p2)]})
  assert not res['aborted'] and res['radius2'] and res['fired']==2
  counts['restored']+=res['restored'];counts['radius2']+=1;counts['retries_total']+=res['retries']
 stats['flag_retry_second_fault']={'cases':96,'counts':dict(counts)}
 r['heldout_physical_trajectories']=stats;r['elapsed_s']=time.monotonic()-t
 Path(out).write_text(json.dumps(r,indent=2)+'\n');print(stats)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('basis');p.add_argument('out');p.add_argument('--group',type=int,default=8);p.add_argument('--flags');a=p.parse_args();main(a.source,a.basis,a.out,a.group,a.flags)
