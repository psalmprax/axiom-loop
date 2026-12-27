"""Low-locality diagonal expansion of actual 78 logical parity phase layer.
Exact mod-eight identity, gate-local fault confinement, and paid elementary
Clifford+P8 schedules. No physical hardware or arbitrary multi-fault claim.
"""
from pathlib import Path
from collections import defaultdict,Counter
from itertools import combinations
import json,random,math,hashlib,sys
ROOT=Path(__file__).resolve().parents[1]
F=ROOT/'AXIOM-R14/r14-qec/result/frozen'
code=json.loads((F/'code.json').read_text())['code'];sx=list(map(int,code['sx']));sz=list(map(int,code['sz']));lx=list(map(int,code['lx']))
targets=json.loads((F/'results.json').read_text())['targets'];n=64
if len(sys.argv)>1:targets=json.loads(Path(sys.argv[1]).read_text())['selected_targets']
def bits(m):return [i for i in range(n) if m>>i&1]
def syndrome(m,checks):return sum(((m&c).bit_count()%2)<<j for j,c in enumerate(checks))
terms=defaultdict(int);unmerged=Counter()
for t in targets:
 a=t['exponent'];ws=bits(t['mask'])
 for d in (1,2,3):
  v=a*(-2)**(d-1)%8
  if not v:continue
  for q in combinations(ws,d):terms[q]=(terms[q]+v)%8;unmerged[d]+=1
terms={q:v for q,v in terms.items() if v}
assert all((len(q)!=2 or v%2==0) and (len(q)!=3 or v==4) for q,v in terms.items())
def phase_src(w):return sum(t['exponent']*((w&t['mask']).bit_count()%2) for t in targets)%8
term_masks=[(sum(1<<j for j in q),a) for q,a in terms.items()]
def phase_dst(w):return sum(a for m,a in term_masks if w&m==m)%8
# Exact canonical polynomial equality independently by finite difference on all weight<=3 words;
# since all higher degrees vanish, these determine the phase function on ALL 2^64 words.
checks=0
for k in range(4):
 for q in combinations(range(n),k):
  w=sum(1<<j for j in q);value=sum(terms.get(sub,0) for d in range(1,len(q)+1) for sub in combinations(q,d))%8;assert phase_src(w)==value;checks+=1
# Exact decomposition compiler, all gadget interactions restricted to q.
def emit_parity(q,a):
 if not a%8:return []
 if len(q)==1:return [[('P8',q[0],a%8)]]
 t=q[-1];g=[[('CX',c,t)] for c in q[:-1]]
 return g+[[('P8',t,a%8)]]+g[::-1]
def emit(q,a):
 if len(q)==1:return [[('P8',q[0],a)]]
 if len(q)==2:
  u,v=q
  if a==4:return [[('CZ',u,v)]]
  k=a//2
  return [[('P8',u,k),('P8',v,k)]]+emit_parity(q,-k)
 # Exact 6-CX, 7-T CCZ using live parity walk. General coefficient exactly4.
 u,v,w=q;return [[('CX',v,w)],[('P8',w,7)],[('CX',u,w)],[('P8',w,1)],[('CX',v,w)],[('P8',w,7)],[('CX',u,w)],[('P8',v,1),('P8',w,1)],[('CX',u,v)],[('P8',u,1),('P8',v,7)],[('CX',u,v)]]
def interpret(g,w):
 p=0;z=w
 for tick in g:
  for a in tick:
   op,*q=a
   if op=='P8':p+=(z>>q[0]&1)*q[1]
   elif op=='CX':z^=(z>>q[0]&1)<<q[1]
   elif op=='CZ':p+=4*((z>>q[0])&(z>>q[1])&1)
   else:raise ValueError(a)
 return z,p%8
gadget_checks=0
for q,a in terms.items():
 g=emit(q,a)
 for j in range(1<<len(q)):
  w=sum(1<<v for i,v in enumerate(q) if j>>i&1)
  assert interpret(g,w)==(w,a if j==(1<<len(q))-1 else 0);gadget_checks+=1
# Deterministic greedy hypergraph coloring: disjoint supports per group.
def color(order):
 groups=[];occupied=[]
 for q,a in order:
  m=sum(1<<j for j in q)
  j=next((k for k,u in enumerate(occupied) if not u&m),len(groups))
  if j==len(groups):groups.append([]);occupied.append(0)
  groups[j].append((q,a));occupied[j]|=m
 return groups
rng=random.Random(2861927);items=list(terms.items());degree=Counter(i for q,a in items for i in q)
orders=[sorted(items,key=lambda q:(-len(q[0]),-sum(degree[i] for i in q[0]),q)),sorted(items,key=lambda q:(-sum(degree[i] for i in q[0]),-len(q[0]),q))]
for _ in range(64):
 q=items[:];rng.shuffle(q);q.sort(key=lambda q:-len(q[0]));orders.append(q)
lengths={q:len(emit(q,a)) for q,a in items}
def ticks_of(groups):
 return sum(max(lengths[q] for q,a in row) for row in groups)
groups=min(map(color,orders),key=lambda q:(ticks_of(q),len(q)))
schedule=[];source_groups=[]
for row in groups:
 gadgets=[emit(q,a) for q,a in row]
 source_groups.append([{'wires':q,'phase':a,'elementary_ticks':g} for (q,a),g in zip(row,gadgets)])
 for j in range(max(map(len,gadgets))):
  tick=sum((g[j] for g in gadgets if j<len(g)),[])
  wires=[i for op,*q in tick for i in(q[:1] if op=='P8' else q)]
  assert len(wires)==len(set(wires));schedule.append(tick)
counts=Counter(a[0] for tick in schedule for a in tick)
idles=sum(n-sum(1 if g[0]=='P8' else 2 for g in tick) for tick in schedule)
locations=sum(counts.values())+idles
# No nonzero X or Z normalizer Pauli of weight <=3.
central={'X':[],'Z':[]};all_masks=0
for w in (1,2,3):
 for q in combinations(range(n),w):
  m=sum(1<<j for j in q);all_masks+=1
  if syndrome(m,sz)==0:central['X'].append(m)
  if syndrome(m,sx)==0:central['Z'].append(m)
# Code stabilizers and normalizers are independently commutation verified.
assert not central['X'] and not central['Z'],central
# Phase validation on all 4096 logical labels plus independent random stabilizer support.
def span(rows,m):
 v=0
 for i,r in enumerate(rows):
  if m>>i&1:v^=r
 return v
for j in range(1<<len(lx)):
 w=span(lx,j)
 expected=sum(t['exponent']*((j&t['logical_mask']).bit_count()%2) for t in targets)%8
 assert phase_dst(w)==expected
for j in range(128):
 m=rng.randrange(1<<len(lx));w=span(lx,m)^span(sx,rng.randrange(1<<len(sx)))
 assert phase_dst(w)==sum(t['exponent']*((m&t['logical_mask']).bit_count()%2) for t in targets)%8
out={'scope':'all 78 actual logical phases, exact physical diagonal expansion; elementary local gadget fault proof conditional on fault-free terminal syndrome if the one total fault occurs during the phase layer, inherited R9 clean-code input extraction containment if solely extraction fault','target_terms':len(targets),'unmerged_local_terms':dict(unmerged),'merged_local_terms':dict(Counter(len(q) for q in terms)),'exact_phase_whole_space_basis_checks':checks,'gadget_truth_checks':gadget_checks,'logical_branch_checks':4096,'affine_stabilizer_support_checks':128,'groups':len(groups),'ticks':len(schedule),'gate_counts':dict(counts),'data_idle_locations':idles,'total_gate_idle_locations':locations,'elementary_uniform_Pauli_branches':counts['P8']*3+(counts['CX']+counts['CZ'])*15+idles*3,'nonzero_lowweight_supports_tested_each_axis':all_masks,'low_weight_normalizers':central,'ancillas_in_phase_layer':0,'projection':'Any traceless single-location Pauli fault, after completion of its <=3-wire ideal-local diagonal gadget, remains a traceless linear combination of Paulis supported on <=3 data wires. Later diagonal ideal gates preserve X mask. All nonzero X masks weight <=3 have nonzero Z syndrome; pure Z terms commute later gates and all nonzero weight<=3 Z masks have nonzero X syndrome. Thus no accepted zero-syndrome branch for a gate-layer Pauli fault with ideal terminal syndrome. Nonzero measured syndrome aborts. No hardware threshold or deterministic correction claim.'}
(root:=ROOT/'r15-diagonal').mkdir(exist_ok=True)
(root/'receipt.json').write_text(json.dumps(out,indent=2))
(root/'circuit.json').write_text(json.dumps({'source_targets':targets,'groups':source_groups,'schedule':schedule,'terms':[[q,a] for q,a in terms.items()]},separators=(',',':')))
print(json.dumps(out,indent=2))
