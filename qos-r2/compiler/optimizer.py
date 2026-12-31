"""Exact shared-control Boolean rank compiler for qos.circuit.v1.

No measurement, extra qubits, lossy approximations or external execution. A
CCX run is rewritten only when a common control is unchanged, and the other
controls and targets are disjoint banks. Everything else is a literal barrier.
"""
from __future__ import annotations
import hashlib,json
from collections import Counter,defaultdict

ARITY={'I':1,'X':1,'Y':1,'Z':1,'H':1,'S':1,'SDG':1,'T':1,'TDG':1,'CX':2,'CZ':2,'SWAP':2,'CCX':3,'CCZ':3}
MAX_COMPONENT=512
if not __debug__:raise RuntimeError("exact compiler proof requires assertions enabled")

def _hash(obj):
 return hashlib.sha256(json.dumps(obj,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def validate(n,gates):
 if type(n) is not int or n<1:raise ValueError('invalid qubit count')
 if not isinstance(gates,(list,tuple)):raise ValueError('gates must be a list')
 out=[]
 for g in gates:
  if not isinstance(g,(list,tuple)) or not g or type(g[0]) is not str or g[0] not in ARITY or len(g)!=ARITY[g[0]]+1:raise ValueError('unsupported or malformed gate')
  if any(type(w)is not int or not(0<=w<n)for w in g[1:])or len(set(g[1:]))!=len(g)-1:raise ValueError('invalid wire coordinates')
  out.append(list(g))
 return out

def _run(gates,start):
 """Maximal CCX run under one literal shared control; two possible controls tracked."""
 g=gates[start];assert g[0]=='CCX';a,b,y=g[1:]
 states={a:({b},{y}),b:({a},{y})};end=start+1
 while end<len(gates)and gates[end][0]=='CCX':
  _,a,b,y=gates[end];next_states={}
  for c,(I,O)in states.items():
   if c!=a and c!=b:continue
   x=b if c==a else a
   if y==c or x in O or y in I:continue
   next_states[c]=(I,O)
  if not next_states:break
  for c,(I,O)in next_states.items():I.add(b if c==a else a);O.add(y)
  states=next_states;end+=1
 c=min(states);return end,c

def _edges(run,c):
 edges=set();counts=Counter()
 for _,a,b,y in run:
  assert c in (a,b);x=b if a==c else a;p=(x,y)
  counts[p]+=1
  if p in edges:edges.remove(p)
  else:edges.add(p)
 return edges,counts

def _components(edges):
 """Each actual nonzero edge belongs to one disjoint connected owner."""
 ai=defaultdict(set);ao=defaultdict(set)
 for i,o in edges:ai[i].add(o);ao[o].add(i)
 seen=set();out=[]
 for first in sorted(ai):
  if first in seen:continue
  I={first};O=set();stack=[first];seen.add(first)
  while stack:
   x=stack.pop()
   for y in ai[x]:
    if y in O:continue
    O.add(y)
    for z in ao[y]:
     if z not in seen:seen.add(z);I.add(z);stack.append(z)
  ii=sorted(I);oo=sorted(O);rowset={o:k for k,o in enumerate(oo)};rows=[0]*len(oo)
  for k,i in enumerate(ii):
   for o in ai[i]:rows[rowset[o]]|=1<<k
  out.append((ii,oo,rows))
 return out

def _swap(g,a,b):
 if a!=b:g.extend((['CX',a,b],['CX',b,a],['CX',a,b]))

def rank_reduce(c,I,O,rows):
 """Construct Q A P^-1 = rectangular identity rank r by reversible CX operations."""
 A=rows.copy();m=len(I);n=len(O);inp=[];out=[];r=0
 for k in range(min(m,n)):
  pivot=None
  for i in range(k,n):
   x=A[i]&~((1<<k)-1)
   if x:pivot=(i,(x&-x).bit_length()-1);break
  if pivot is None:break
  i,j=pivot
  if i!=k:A[i],A[k]=A[k],A[i];_swap(out,O[i],O[k])
  if j!=k:
   for z in range(n):
    if ((A[z]>>j)^(A[z]>>k))&1:A[z]^=(1<<j)|(1<<k)
   _swap(inp,I[j],I[k])
  assert (A[k]>>k)&1
  # Row add: output basis CNOT O[k] -> O[i].
  for i in range(n):
   if i!=k and (A[i]>>k)&1:A[i]^=A[k];out.append(['CX',O[k],O[i]])
  # Column add col k to col j: input basis CNOT I[j] -> I[k].
  for j in range(m):
   if j!=k and (A[k]>>j)&1:
    for i in range(n):
     if (A[i]>>k)&1:A[i]^=1<<j
    inp.append(['CX',I[j],I[k]])
  r+=1
 assert A==[1<<i if i<r else 0 for i in range(n)]
 gates=inp+out+[['CCX',c,I[k],O[k]]for k in range(r)]+list(reversed(out))+list(reversed(inp))
 return gates,r

def fanout_reduce(c,I,O,rows):
 """Stronger conventional baseline: per-row parity or per-column fanout,
 evaluated without any extra clean ancilla. Uses min(active rows,active cols)."""
 m=len(I);n=len(O);g=[]
 if m<=n:
  for i,x in enumerate(I):
   ys=[O[j]for j,row in enumerate(rows)if row>>i&1];assert ys
   t=ys[0];before=[['CX',t,y]for y in ys[1:]]
   g+=before+[['CCX',c,x,t]]+list(reversed(before))
 else:
  for y,row in zip(O,rows):
   xs=[I[i]for i in range(m)if row>>i&1];assert xs
   t=xs[0];before=[['CX',x,t]for x in xs[1:]]
   g+=before+[['CCX',c,t,y]]+list(reversed(before))
 return g,min(m,n)

def independent_rank(rows,m):
 """Column-wise XOR basis, independent from row/column compiler elimination."""
 basis={}
 for j in range(m):
  v=0
  for i,r in enumerate(rows):v|=((r>>j)&1)<<i
  while v:
   p=v.bit_length()-1
   if p not in basis:basis[p]=v;break
   v^=basis[p]
 return len(basis)

def verify_component(c,I,O,rows,gates):
 """Independent exact arbitrary-dirty Boolean ANF checker. It does not
 trust the compiler's elimination witness or assume initialized output bits."""
 m=len(I);n=len(O);allw=I+O+[c];assert len(set(allw))==m+n+1
 f={w:1<<i for i,w in enumerate(allw)};off=m+n+1;lim=(1<<m)-1
 for g in gates:
  if g[0]=='CX':_,x,y=g;assert x in f and y in f and y!=c;f[y]^=f[x]
  elif g[0]=='CCX':
   _,a,b,y=g;assert c in (a,b)and y!=c and f[c]==1<<(m+n);x=b if a==c else a
   assert f[x]&~lim==0;f[y]^=f[x]<<off
  else:raise AssertionError('unsupported candidate gate in proof')
 for i,w in enumerate(I):assert f[w]==1<<i
 for j,w in enumerate(O):assert f[w]==(1<<(m+j))^(rows[j]<<off)
 assert f[c]==1<<(m+n)
 return m+n+1

def optimize(n,gates,*,max_component=MAX_COMPONENT):
 """Return {'gates': executable IR gate list, 'receipt': proof/resource record}.
 Large components beyond the exact resource cap remain conventional and are
 explicitly counted. No source mutation. Verify every emitted component.
 """
 if type(max_component)is not int or not(1<=max_component<=MAX_COMPONENT):raise ValueError("invalid exact component resource cap")
 src=validate(n,gates);output=[];strong=[];records=[];i=0;run_count=0;cancel=0;skips=0;symbolic=0
 while i<len(src):
  if src[i][0]!='CCX':output.append(src[i]);strong.append(src[i]);i+=1;continue
  end,c=_run(src,i);run=src[i:end];edges,counts=_edges(run,c);cancel+=len(run)-len(edges);run_count+=1
  for inp,out,rows in _components(edges):
   original=sum(r.bit_count()for r in rows)
   if max(len(inp),len(out))>max_component:
    g=[['CCX',c,inp[j],w]for w,r in zip(out,rows)for j in range(len(inp))if r>>j&1]
    output.extend(g);strong.extend(g);skips+=1;records.append({'control':c,'inputs':len(inp),'outputs':len(out),'nonzero_edges':original,'skipped':'component dimension cap'});continue
   opt,r=rank_reduce(c,inp,out,rows);alt,fr=fanout_reduce(c,inp,out,rows)
   assert r==independent_rank(rows,len(inp)) and r<=fr<=original
   symbolic+=verify_component(c,inp,out,rows,opt);verify_component(c,inp,out,rows,alt)
   # Do not inflate CX cost when the rank factor is equal: both exact alternatives.
   # Rank is optimal inside the classical reversible gate model for this component.
   if r==fr and len(alt)<len(opt):opt=alt;selected='fanout-tie'
   else:selected='rank'
   output.extend(opt);strong.extend(alt);records.append({'control':c,'inputs':len(inp),'outputs':len(out),'nonzero_edges':original,'rank':r,'fanout_T':fr,'candidate_CX':sum(g[0]=='CX'for g in opt),'candidate_T':sum(g[0]=='CCX'for g in opt),'selected':selected,'matrix_sha256':_hash([inp,out,rows]),'candidate_sha256':_hash(opt),'arbitrary_dirty_ANF_verified':True})
  i=end
 def ct(g):return dict(sorted(Counter(x[0]for x in g).items()))
 rec={'version':'qos.compiler.rank.v1','qubits':n,'source_gate_hash':_hash(src),'candidate_gate_hash':_hash(output),'source_operations':len(src),'strong_operations':len(strong),'candidate_operations':len(output),'source_counts':ct(src),'strong_counts':ct(strong),'candidate_counts':ct(output),'ccx_runs':run_count,'duplicate_ccx_cancelled':cancel,'components':len(records),'skipped_components':skips,'symbolic_output_identities':symbolic,'verified':True,'scope':'complete exact Boolean basis permutation on each supported contiguous shared-control block, hence coherent unitary equality; no general quantum circuit minimality claimed','records':records}
 rec['toffoli_like_policy']='CCX plus CCZ; all other supported gates preserved as counted (no T-equivalent claims)'
 rec['source_toffoli_like']=sum(rec['source_counts'].get(x,0)for x in ('CCX','CCZ'))
 rec['candidate_toffoli_like']=sum(rec['candidate_counts'].get(x,0)for x in ('CCX','CCZ'))
 return {'gates':output,'receipt':rec,'strong_gates':strong}

def optimize_circuit(circuit):
 if not isinstance(circuit,dict)or circuit.get('version')!='qos.circuit.v1':raise ValueError('unsupported circuit IR version')
 r=optimize(circuit.get('qubits'),circuit.get('gates'));n=circuit['qubits'];measure=circuit.get('measure',[])
 if not isinstance(measure,list)or any(type(x)is not int or not(0<=x<n)for x in measure) or len(set(measure))!=len(measure):raise ValueError('invalid measure list')
 return {'circuit':{'version':'qos.circuit.v1','qubits':n,'gates':r['gates'],'measure':measure.copy()},'receipt':r['receipt']}
