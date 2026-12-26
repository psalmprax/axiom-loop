"""Independent exact structural certificates + 64-way differential tests.
The verifier never imports compile_checkpoints. Source bit streams are replayed
separately by checkpoint_snapshot.cpp; tests include conditional phase and HMR.
"""
import json,struct,hashlib,random,collections,sys
from pathlib import Path
ROOT=Path('r25/checkpoints'); MASK=(1<<64)-1
def read(p):
 out=[]
 for l in p.read_text().splitlines():
  if not l.strip():continue
  t=l.split();op=t[0];q=tuple(int(x[1:]) for x in t[1:] if x.startswith('q'))
  bit=next((int(x[1:]) for x in t[1:t.index('if') if 'if' in t else len(t)] if x.startswith('b')),None)
  guard=int(t[-1][1:]) if 'if' in t else None
  out.append((op,q,bit,guard))
 return out
def mul(a,b):
 z=set()
 for x in a:
  for y in b:z.symmetric_difference_update({tuple(sorted(set(x+y)))})
 return z
def symbolic(enc,omitted):
 v=[{(i,)} for i in range(900)]
 for op,q,b,g in enc:
  assert b is None and g is None
  if op=='X':v[q[0]]^={()}
  elif op=='CX':v[q[-1]]^=v[q[0]]
  elif op=='CCX':v[q[-1]]^=mul(v[q[0]],v[q[1]])
  else:raise ValueError(op)
 assert all(v[i]==omitted.get(i,{(i,)}) for i in range(900))
def sim(v,ops,bits,tape):
 v=v.copy();bits=bits.copy();phase=0;guards=[MASK];draw=iter(tape);conditional_t=0
 for op,q,b,g in ops:
  mask=guards[-1] & (bits[g] if g is not None else MASK)
  if op=='PUSH_CONDITION':guards.append(mask)
  elif op=='POP_CONDITION':guards.pop()
  elif op=='X':v[q[0]]^=mask
  elif op=='CX':v[q[1]]^=v[q[0]]&mask
  elif op=='CCX':v[q[2]]^=v[q[0]]&v[q[1]]&mask;conditional_t+=mask.bit_count()
  elif op=='SWAP':
   x=(v[q[0]]^v[q[1]])&mask;v[q[0]]^=x;v[q[1]]^=x
  elif op=='CSWAP':
   x=v[q[0]]&(v[q[1]]^v[q[2]])&mask;v[q[1]]^=x;v[q[2]]^=x;conditional_t+=mask.bit_count()
  elif op in ('NEG','Z','CZ','CCZ'):
   p=mask
   for j in q:p&=v[j]
   phase^=p
   if op=='CCZ':conditional_t+=mask.bit_count()
  elif op=='HMR':
   r=next(draw);phase^=v[q[0]]&r&mask;v[q[0]]&=~mask;bits[b]=(bits[b]&~mask)|(r&mask)
  elif op=='BIT_STORE0':bits[b]&=~mask
  elif op=='BIT_STORE1':bits[b]|=mask
  elif op=='BIT_INVERT':bits[b]^=mask
  else:raise ValueError(op)
 assert len(guards)==1 and next(draw,None) is None
 return v,bits,phase,conditional_t
def main():
 allrec=json.load(open(ROOT/'manifest.json'));records=[]
 for r in allrec['windows']:
  idx=r['index'];d=ROOT/str(idx);m=json.load(open(d/'manifest.json'))
  for n,h in m['hashes'].items():assert hashlib.sha256((d/(n+'.kmx')).read_bytes()).hexdigest()==h
  enc,dec,old,new=[read(d/(n+'.kmx')) for n in ('encode','decode','source','reduced')]
  keep=m['physical_to_original'];om=set(m['omitted']);assert len(keep)==m['width'] and set(keep)|om==set(range(900)) and not set(keep)&om
  inv={int(q):{tuple(t) for t in p} for q,p in m['constraints'].items()}
  assert set(inv)==om and enc[::-1]==dec
  for q,p in inv.items():assert (q,) in p and not {x for a in p-{(q,)} for x in a}&om
  symbolic(enc,inv)
  # Recompute structural conjugacy and check *all* q roles, measurement
  # destinations, guards, classical instructions and operation order.
  changed=set();assert len(old)==len(new)
  for a,b in zip(old,new):
   op,q,bit,g=a;op2,qq,bit2,g2=b
   assert (op,tuple(keep[x] for x in qq),bit,g)==a and (op2,bit2,g2)==(op,bit,g)
   assert not set(q)&om
   if op in ('X','CX','CCX','HMR'):changed.add(q[-1])
   if op=='SWAP':changed.update(q)
   if op=='CSWAP':changed.update(q[1:])
  assert not changed & {x for p in inv.values() for a in p for x in a}
  bset={x for op,q,b,g in old for x in (b,g) if x is not None};hcount=sum(op=='HMR' for op,*_ in old)
  rng=random.Random(652911+idx)
  ccx=0
  for seed in (4813,91241,145721,'synthetic'):
   if seed=='synthetic':
    # Arbitrary input satisfying only the proved constraints: stronger than a
    # specific syndrome sample; no reliance on source phase or branch history.
    state=[rng.getrandbits(64) for _ in range(900)]
    for q,p in inv.items():
     val=0
     for a in p-{(q,)}:
      term=MASK
      for j in a:term&=state[j]
      val^=term
     state[q]=val
   else:state=list(struct.unpack('<900Q',Path(f'r25/snapshots/{seed}.{idx}.bin').read_bytes()))
   bits={b:rng.getrandbits(64) for b in bset};tape=[rng.getrandbits(64) for _ in range(hcount)]
   v,_,ep,t1=sim(state,enc,{},[]);assert ep==0 and not any(v[q] for q in om),(idx,seed,'dirty')
   expected,eb,es,t0=sim(state,old,bits,tape)
   w,wb,ws,t2=sim([v[q] for q in keep],new,bits,tape)
   expanded=[0]*900
   for q,x in zip(keep,w):expanded[q]=x
   got,_,dp,t3=sim(expanded,dec,{},[])
   assert got==expected and wb==eb and ws^ep^dp==es and t0==t2,(idx,seed)
   ccx+=t1+t3
  records.append({'index':idx,'width':len(keep),'peak_steps':m['peak_steps'],'roundtrip_ccx':m['roundtrip_ccx'],'source_ops':len(old),'actual_syndrome_shots':192,'synthetic_shots':64,'phase_and_classical_exact':True,'symbolic_encoder_and_restore_exact':True,'independent_remap_exact':True})
  print('verified',idx,len(keep),flush=True)
 a=[x for x in records if x['roundtrip_ccx']==0];b=[x for x in records if x['roundtrip_ccx']>0]
 receipt={'status':'PASS_LOCAL_EXACT_ON_CERTIFIED_SUBSPACE','source_sha256':allrec['source_sha256'],'compiled_windows':len(records),'zero_extra_t_windows':len(a),'minimum_width':min(x['width'] for x in records),'zero_extra_t_peak_steps':sum(x['peak_steps'] for x in a),'local_peak_steps_covered':sum(x['peak_steps'] for x in records),'source_peak_steps':allrec['total_peak_steps'],'total_roundtrip_ccx_if_all_used':sum(x['roundtrip_ccx'] for x in records),'actual_syndrome_window_shots':sum(x['actual_syndrome_shots'] for x in records),'synthetic_window_shots':sum(x['synthetic_shots'] for x in records),'zero_extra_t_width_histogram':dict(collections.Counter(x['width'] for x in a)),'full_decoder_width_reduced':False,'records':records}
 Path('r25/checkpoint-verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print({k:v for k,v in receipt.items() if k!='records'})
if __name__=='__main__':main()
