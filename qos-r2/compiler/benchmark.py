"""Fixed 100000-wire heterogeneous reversible arithmetic workload.
The benchmark is NOT a generic universal quantum simulator or artificial
padding: every wire appears in a nonzero controlled linear data update.
"""
from __future__ import annotations
import argparse,gzip,hashlib,json,random,time
from pathlib import Path
from collections import Counter
from optimizer import optimize,independent_rank,verify_component
HERE=Path(__file__).parent

def canonical(x):return json.dumps(x,separators=(',',':'),sort_keys=True).encode()
def sha(x):return hashlib.sha256(canonical(x)).hexdigest()

def plan(n,seed,heldout=False):
 rng=random.Random(seed);wires=list(range(n));rng.shuffle(wires);pos=0;blocks=[]
 while pos<n:
  left=n-pos
  if left<80:size=left
  else:
   size=min(left,rng.choice([43,57,79,97,113,127] if heldout else [49,65,81,97,129]))
   if 0<left-size<3:size=left
  if size<3:raise AssertionError('unusable tail')
  m=max(1,min(size-2,(size-1)//2+rng.randint(-max(1,size//7),max(1,size//7))));k=size-1-m
  lim=min(m,k);kind=rng.randrange(10)
  if heldout:
   r=min(lim,1 if kind==0 else 2 if kind<=2 else 5 if kind<=4 else max(1,lim//5)if kind<=6 else max(1,lim//2)if kind<=8 else lim)
  else:
   r=min(lim,1 if kind<=1 else 3 if kind<=3 else 7 if kind<=6 else max(1,lim//3)if kind<=8 else lim)
  # U,V have explicit full row/column rank witnesses. All rows/columns nonzero.
  U=[1<<i for i in range(r)]+[rng.randint(1,(1<<r)-1)for _ in range(k-r)]
  V=[1<<i for i in range(r)]+[rng.randint(1,(1<<r)-1)for _ in range(m-r)]
  rng.shuffle(U);rng.shuffle(V)
  rows=[]
  for u in U:
   row=0
   for j,v in enumerate(V):row|=((u&v).bit_count()&1)<<j
   assert row;rows.append(row)
  assert all(any(row>>j&1 for row in rows)for j in range(m))
  assert independent_rank(rows,m)==r
  c=wires[pos];I=wires[pos+1:pos+1+m];O=wires[pos+1+m:pos+size]
  blocks.append({'control':c,'inputs':I,'outputs':O,'rows':rows,'rank':r,'family':'full-rank'if r==lim else ('rank-one'if r==1 else 'low-rank')})
  pos+=size
 assert sorted(w for b in blocks for w in [b['control'],*b['inputs'],*b['outputs']])==list(range(n))
 return blocks

def conventional(blocks,seed):
 rng=random.Random(seed);g=[]
 for b in blocks:
  local=[];c=b['control'];I=b['inputs'];O=b['outputs']
  for row,y in zip(b['rows'],O):
   for j,x in enumerate(I):
    if row>>j&1:local.append(['CCX',c,x,y] if rng.getrandbits(1) else ['CCX',x,c,y])
  rng.shuffle(local);g.extend(local)
 return g

def replay(n,gates,state):
 """Independent executable bitplane interpreter: each integer is 64 literal
 computational-basis trajectories. Does not expand a statevector."""
 q=state.copy()
 for g in gates:
  op=g[0]
  if op=='CX':q[g[2]]^=q[g[1]]
  elif op=='CCX':q[g[3]]^=q[g[1]]&q[g[2]]
  elif op=='X':q[g[1]]^=(1<<64)-1
  else:raise ValueError('unsupported literal replay gate')
 return q

def oracle(blocks,state):
 """Direct independent mathematical target from original matrix rows."""
 q=state.copy()
 for b in blocks:
  c=state[b['control']];I=b['inputs'];O=b['outputs']
  for row,y in zip(b['rows'],O):
   a=0
   while row:
    x=row&-row;row^=x;a^=state[I[x.bit_length()-1]]
   q[y]^=c&a
 return q

def count(g):return dict(sorted(Counter(x[0]for x in g).items()))
def used(g):return len({q for x in g for q in x[1:]})

def run(n,seed,heldout,out):
 blocks=plan(n,seed,heldout);source=conventional(blocks,seed^0x39ad11);t=time.perf_counter_ns();o=optimize(n,source);ns=time.perf_counter_ns()-t
 candidate=o['gates'];strong=o['strong_gates'];receipt=o['receipt'];lower=sum(b['rank']for b in blocks)
 assert receipt['skipped_components']==0 and receipt['candidate_counts']['CCX']==lower
 assert used(source)==used(candidate)==used(strong)==n
 # Independent re-check: source, stronger and optimized actual ordered gates.
 results=[];nondirty=0
 for s in (seed^0x728aa19,seed^0x145918d):
  rng=random.Random(s);state=[rng.getrandbits(64)for _ in range(n)];expected=oracle(blocks,state);assert any(a!=b for a,b in zip(state,expected));rec={'seed':s,'shots':64,'nonzero_input_planes':sum(x!=0 for x in state),'changed_output_planes':sum(x!=y for x,y in zip(state,expected)),'output_sha256':hashlib.sha256(b''.join(x.to_bytes(8,'little')for x in expected)).hexdigest()}
  for label,g in [('conventional',source),('strong',strong),('optimized',candidate)]:
   t=time.perf_counter_ns();actual=replay(n,g,state);ns2=time.perf_counter_ns()-t;assert actual==expected;rec[label]={'actual_literal_gates':len(g),'basis_lanes':64,'wire_bit_comparisons':64*n,'time_ns':ns2}
  results.append(rec)
 # Deliberate omission controls: each selected component's first CCX removal
 # must be detected by independent ANF and/or direct replay on nonzero witness.
 # Primary block-level exact ANF already covers arbitrary dirty states.
 controls=0
 for b in blocks[:min(64,len(blocks))]:
  c=b['control'];I=b['inputs'];O=b['outputs'];rows=b['rows']
  from optimizer import rank_reduce
  g,r=rank_reduce(c,I,O,rows);item=next(i for i,x in enumerate(g)if x[0]=='CCX');bad=g[:item]+g[item+1:]
  try:verify_component(c,I,O,rows,bad)
  except AssertionError:controls+=1
  else:raise AssertionError('omission accepted')
 assert controls==min(64,len(blocks))
 tag='heldout'if heldout else 'primary';out.mkdir(parents=True,exist_ok=True)
 # Source and optimized circuits include every wire as a real algebraic operand.
 artifacts={}
 for name,g in [('source',source),('strong',strong),('optimized',candidate)]:
  circ={'version':'qos.circuit.v1','qubits':n,'gates':g,'measure':[]};raw=canonical(circ);path=out/f'{tag}-{name}.json.gz'
  with gzip.GzipFile(filename='',mode='wb',fileobj=path.open('wb'),mtime=0)as z:z.write(raw)
  artifacts[name]={'path':path.name,'sha256_canonical':hashlib.sha256(raw).hexdigest(),'compressed_bytes':path.stat().st_size,'gate_count':len(g),'counts':count(g),'used_wires':used(g)}
 rec={'passed':True,'tag':tag,'qubits':n,'seed':seed,'used_wires':n,'blocks':len(blocks),'family_histogram':dict(Counter(b['family']for b in blocks)),'rank_histogram':dict(sorted(Counter(b['rank']for b in blocks).items())),'exact_classical_reversible_Toffoli_lower_bound':lower,'lower_bound_scope':'measurement-free X/CX/SWAP/CCX Boolean permutation implementations (any arbitrary dirty intermediate and clean extra scratch), no arbitrary quantum or measurement-based lower bound','source_T':count(source)['CCX'],'strong_T':count(strong)['CCX'],'candidate_T':count(candidate)['CCX'],'source_operations':len(source),'strong_operations':len(strong),'candidate_operations':len(candidate),'compiler_time_ns':ns,'symbolic_output_identities':receipt['symbolic_output_identities'],'actual_dirty_basis_lanes_each':128,'actual_wire_bit_comparisons_each':128*n,'omitted_gate_controls_rejected':controls,'analytical_basis_states_covered':str(1<<n) if n<10000 else f'2^{n}','artifacts':artifacts,'literal_replay':results,'semantic_note':'exact equality of Boolean basis permutations lifts linearly to equality on arbitrary amplitudes, but bitplane runtime itself is computational basis only'}
 (out/f'{tag}-receipt.json').write_text(json.dumps(rec,indent=2));(out/f'{tag}-compiler-proof.json').write_text(json.dumps(receipt,indent=2));(out/f'{tag}-blocks.json').write_text(json.dumps(blocks,separators=(',',':')))
 print(json.dumps({k:v for k,v in rec.items()if k not in ('literal_replay','artifacts','rank_histogram')},indent=2),flush=True);return rec

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--qubits',type=int,default=100000);p.add_argument('--out',type=Path,default=HERE/'output');p.add_argument('--heldout',action='store_true');p.add_argument('--seed',type=int);a=p.parse_args();run(a.qubits,a.seed if a.seed is not None else (202612311551 if a.heldout else 202612311541),a.heldout,a.out)
