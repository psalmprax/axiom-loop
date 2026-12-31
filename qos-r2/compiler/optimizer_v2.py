"""Exact rank-minimal compiler portfolio with no physical pivot swaps.
V1 retained as a fallback; every selected component is independently ANF
verified. Rank and Boolean lower bound unchanged, only linear-gate costs.
"""
from collections import Counter
try:
 from .optimizer import (validate,_run,_edges,_components,_hash,rank_reduce,fanout_reduce,independent_rank,verify_component,MAX_COMPONENT)
except ImportError:
 from optimizer import (validate,_run,_edges,_components,_hash,rank_reduce,fanout_reduce,independent_rank,verify_component,MAX_COMPONENT)

def rank_no_swap(c,I,O,rows,policy='first'):
 A=rows.copy();m=len(I);n=len(O);active=list(range(n));cols=(1<<m)-1;inp=[];out=[];pivots=[]
 while active and cols:
  pivot=None
  if policy=='first':
   for i in active:
    x=A[i]&cols
    if x:pivot=(i,(x&-x).bit_length()-1);break
  elif policy in ('minsum','markowitz'):
   coldeg=[0]*m;nonzero=[]
   for i in active:
    row=A[i]&cols
    if row:
     nonzero.append((i,row,row.bit_count()))
     x=row
     while x:p=x&-x;x^=p;coldeg[p.bit_length()-1]+=1
   best=None
   for i,row,rd in nonzero:
    x=row
    while x:
     p=x&-x;x^=p;j=p.bit_length()-1;cd=coldeg[j];cost=rd+cd-2;fill=(rd-1)*(cd-1)
     key=(cost,fill,i,j)if policy=='minsum'else(fill,cost,i,j)
     if best is None or key<best:best=key;pivot=(i,j)
  else:raise ValueError('unknown pivot policy')
  if pivot is None:break
  i,j=pivot;assert i in active and (cols>>j)&1 and (A[i]>>j)&1
  # Eliminate using physical wires directly, never align pivots via SWAP.
  for z in active:
   if z!=i and (A[z]>>j)&1:A[z]^=A[i];out.append(['CX',O[i],O[z]])
  x=A[i]&~(1<<j)
  while x:
   p=x&-x;x^=p;k=p.bit_length()-1
   assert (cols>>k)&1;A[i]^=p;inp.append(['CX',I[k],I[j]])
  assert A[i]==1<<j
  active.remove(i);cols^=1<<j;pivots.append((i,j))
 expected=[0]*n
 for i,j in pivots:expected[i]=1<<j
 assert A==expected
 gates=inp+out+[['CCX',c,I[j],O[i]]for i,j in pivots]+list(reversed(out))+list(reversed(inp))
 return gates,len(pivots)

def optimize(n,gates,*,max_component=MAX_COMPONENT):
 if type(max_component)is not int or not(1<=max_component<=MAX_COMPONENT):raise ValueError("invalid exact component resource cap")
 src=validate(n,gates);output=[];strong=[];records=[];i=0;run_count=0;cancel=0;skips=0;symbolic=0;policy_counts=Counter()
 while i<len(src):
  if src[i][0]!='CCX':output.append(src[i]);strong.append(src[i]);i+=1;continue
  end,c=_run(src,i);run=src[i:end];edges,_=_edges(run,c);cancel+=len(run)-len(edges);run_count+=1
  for inp,out,rows in _components(edges):
   original=sum(r.bit_count()for r in rows)
   if max(len(inp),len(out))>max_component:
    g=[['CCX',c,inp[j],w]for w,r in zip(out,rows)for j in range(len(inp))if r>>j&1];output.extend(g);strong.extend(g);skips+=1;records.append({'control':c,'nonzero_edges':original,'skipped':'component dimension cap'});continue
   v1,r=rank_reduce(c,inp,out,rows);alt,fr=fanout_reduce(c,inp,out,rows);assert r==independent_rank(rows,len(inp))
   pool=[('v1',v1)]
   for p in ('first','minsum','markowitz'):
    cand,rr=rank_no_swap(c,inp,out,rows,p);assert rr==r;verify_component(c,inp,out,rows,cand);pool.append((p,cand))
   verify_component(c,inp,out,rows,alt)
   if r==fr:pool.append(('fanout-tie',alt))
   label,g=min(pool,key=lambda z:(len(z[1]),z[0]));assert sum(x[0]=='CCX'for x in g)==r
   symbolic+=verify_component(c,inp,out,rows,g);output.extend(g);strong.extend(alt);policy_counts[label]+=1
   records.append({'control':c,'inputs':len(inp),'outputs':len(out),'nonzero_edges':original,'rank':r,'fanout_T':fr,'selected':label,'candidate_T':r,'candidate_CX':len(g)-r,'policy_ops':{p:len(x)for p,x in pool},'matrix_sha256':_hash([inp,out,rows]),'candidate_sha256':_hash(g),'arbitrary_dirty_ANF_verified':True})
  i=end
 def ct(g):return dict(sorted(Counter(x[0]for x in g).items()))
 rec={'version':'qos.compiler.rank.v2','qubits':n,'source_gate_hash':_hash(src),'candidate_gate_hash':_hash(output),'source_operations':len(src),'strong_operations':len(strong),'candidate_operations':len(output),'source_counts':ct(src),'strong_counts':ct(strong),'candidate_counts':ct(output),'ccx_runs':run_count,'duplicate_ccx_cancelled':cancel,'components':len(records),'skipped_components':skips,'symbolic_output_identities':symbolic,'verified':True,'policy_counts':dict(sorted(policy_counts.items())),'scope':'measurement-free exact shared-control bilinear rank, all supported arbitrary dirty component ANF verified; V1 and fanout fallback; no universal quantum lower bound','records':records}
 rec['toffoli_like_policy']='CCX plus CCZ; all other supported gates preserved as counted (no T-equivalent claims)'
 rec['source_toffoli_like']=sum(rec['source_counts'].get(x,0)for x in ('CCX','CCZ'))
 rec['candidate_toffoli_like']=sum(rec['candidate_counts'].get(x,0)for x in ('CCX','CCZ'))
 return {'gates':output,'receipt':rec,'strong_gates':strong}

def optimize_circuit(circuit):
 if not isinstance(circuit,dict)or circuit.get('version')!='qos.circuit.v1':raise ValueError('unsupported circuit IR version')
 r=optimize(circuit.get('qubits'),circuit.get('gates'));n=circuit['qubits'];measure=circuit.get('measure',[])
 if not isinstance(measure,list)or any(type(x)is not int or not(0<=x<n)for x in measure) or len(set(measure))!=len(measure):raise ValueError('invalid measure list')
 return {'circuit':{'version':'qos.circuit.v1','qubits':n,'gates':r['gates'],'measure':measure.copy()},'receipt':r['receipt']}
