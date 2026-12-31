"""Proof-carrying V3 linear geometry portfolio, retaining V2 floor."""
from collections import Counter
try:
 from .optimizer import *
 from .optimizer import _run,_edges,_components,_hash
 from .optimizer_v2 import rank_no_swap
except ImportError:
 from optimizer import *
 from optimizer import _run,_edges,_components,_hash
 from optimizer_v2 import rank_no_swap

def dual(rows,m):
 return [sum(((v>>j)&1)<<i for i,v in enumerate(rows))for j in range(m)]

def precondition(c,I,O,rows,policy,threshold=0):
 A=rows.copy();n=len(O);m=len(I);left=[];right=[]
 def reduce_axis(vals,wires,g,reverse=False):
  # Repeated row/column masks carry identical geometric directions.
  seen={}
  for i,v in enumerate(vals):
   if not v:continue
   if v in seen:
    j=seen[v];vals[i]=0;g.append(['CX',wires[i],wires[j]]if reverse else ['CX',wires[j],wires[i]])
   else:seen[v]=i
  # Sparse transvection descent. Decreasing weight ensures finite exact search.
  if threshold:
   for _ in range(len(vals)*2):
    best=None
    for i,x in enumerate(vals):
     if x.bit_count()<threshold+1:continue
     for j,y in enumerate(vals):
      if i==j or not y:continue
      gain=x.bit_count()-(x^y).bit_count()
      if gain>=threshold:
       key=(-gain,(x^y).bit_count(),i,j)
       if best is None or key<best:best=key
    if best is None:break
    _,_,i,j=best;vals[i]^=vals[j];g.append(['CX',wires[i],wires[j]]if reverse else ['CX',wires[j],wires[i]])
  return vals
 A=reduce_axis(A,O,left)
 B=reduce_axis(dual(A,m),I,right,True);A=dual(B,n)
 # Rank remaining nonzero geometry. Frames still refer to original dirty wires.
 ii=[j for j,v in enumerate(B)if v];oo=[i for i,v in enumerate(A)if v]
 R=[sum(((A[i]>>j)&1)<<k for k,j in enumerate(ii))for i in oo]
 g,r=rank_no_swap(c,[I[j]for j in ii],[O[i]for i in oo],R,policy)
 return left+right+g+list(reversed(right))+list(reversed(left)),r

def commute(a,b):
 # CX/CCX permutations commute iff neither writes an operand of the other.
 return a[-1] not in b[1:-1] and b[-1] not in a[1:-1]

def cancel_frames(g):
 """Cancel equal transvections through exact dependency-safe interval."""
 out=[]
 for x in g:
  if x[0]=='CX':
   for j in range(len(out)-1,-1,-1):
    y=out[j]
    if x==y:out.pop(j);break
    if not commute(x,y):out.append(x);break
   else:out.append(x)
  else:out.append(x)
 return out

def optimize(n,gates,*,max_component=MAX_COMPONENT,deep=True):
 if type(max_component)is not int or not(1<=max_component<=MAX_COMPONENT):raise ValueError("invalid exact component resource cap")
 src=validate(n,gates);output=[];strong=[];records=[];i=0;run_count=0;cancel=0;skips=0;symbolic=0;policy_counts=Counter();v2_ops=0
 while i<len(src):
  if src[i][0]!='CCX':output.append(src[i]);strong.append(src[i]);i+=1;v2_ops+=1;continue
  end,c=_run(src,i);run=src[i:end];edges,_=_edges(run,c);cancel+=len(run)-len(edges);run_count+=1
  for inp,out,rows in _components(edges):
   original=sum(r.bit_count()for r in rows)
   if max(len(inp),len(out))>max_component:
    g=[['CCX',c,inp[j],w]for w,r in zip(out,rows)for j in range(len(inp))if r>>j&1];output.extend(g);strong.extend(g);skips+=1;v2_ops+=len(g);records.append({'control':c,'nonzero_edges':original,'skipped':'component dimension cap'});continue
   v1,r=rank_reduce(c,inp,out,rows);alt,fr=fanout_reduce(c,inp,out,rows);assert r==independent_rank(rows,len(inp))
   pool=[('v1',v1)]
   for p in ('first','minsum','markowitz'):
    cand,rr=rank_no_swap(c,inp,out,rows,p);assert rr==r;verify_component(c,inp,out,rows,cand);pool.append((p,cand))
   verify_component(c,inp,out,rows,alt)
   if r==fr:pool.append(('fanout-tie',alt))
   oldlabel,old=min(pool,key=lambda z:(len(z[1]),z[0]));v2_ops+=len(old)
   for p in ('first','minsum','markowitz'):
    cand,rr=precondition(c,inp,out,rows,p);assert rr==r;verify_component(c,inp,out,rows,cand);pool.append(('dedup-'+p,cand))
   # Larger exact descent is bounded; do not make high-rank workloads intractable.
   if deep and r<=12:
    for th in (3,6):
     cand,rr=precondition(c,inp,out,rows,'markowitz',th);assert rr==r;verify_component(c,inp,out,rows,cand);pool.append(('sparse-'+str(th),cand))
   label,g=min(pool,key=lambda z:(len(z[1]),z[0]));g2=cancel_frames(g);verify_component(c,inp,out,rows,g2)
   if len(g2)<len(g):label+='+cancel';g=g2
   assert sum(x[0]=='CCX'for x in g)==r
   symbolic+=verify_component(c,inp,out,rows,g);output.extend(g);strong.extend(alt);policy_counts[label]+=1
   records.append({'control':c,'inputs':len(inp),'outputs':len(out),'nonzero_edges':original,'rank':r,'fanout_T':fr,'selected':label,'candidate_T':r,'candidate_CX':len(g)-r,'v2_operations':len(old),'policy_ops':{p:len(x)for p,x in pool},'matrix_sha256':_hash([inp,out,rows]),'candidate_sha256':_hash(g),'arbitrary_dirty_ANF_verified':True})
  i=end
 def ct(g):return dict(sorted(Counter(x[0]for x in g).items()))
 rec={'version':'qos.compiler.rank.v3','qubits':n,'source_gate_hash':_hash(src),'candidate_gate_hash':_hash(output),'source_operations':len(src),'strong_operations':len(strong),'v2_operations':v2_ops,'candidate_operations':len(output),'source_counts':ct(src),'strong_counts':ct(strong),'candidate_counts':ct(output),'ccx_runs':run_count,'duplicate_ccx_cancelled':cancel,'components':len(records),'skipped_components':skips,'symbolic_output_identities':symbolic,'verified':True,'policy_counts':dict(sorted(policy_counts.items())),'scope':'measurement-free exact shared-control bilinear rank, all supported arbitrary dirty component ANF verified; V2 fallback; no universal quantum lower bound','records':records}
 rec['toffoli_like_policy']='CCX plus CCZ; all other supported gates preserved as counted (no T-equivalent claims)'
 rec['source_toffoli_like']=sum(rec['source_counts'].get(x,0)for x in ('CCX','CCZ'));rec['candidate_toffoli_like']=sum(rec['candidate_counts'].get(x,0)for x in ('CCX','CCZ'))
 return {'gates':output,'receipt':rec,'strong_gates':strong}

def optimize_circuit(circuit):
 if not isinstance(circuit,dict)or circuit.get('version')!='qos.circuit.v1':raise ValueError('unsupported circuit IR version')
 r=optimize(circuit.get('qubits'),circuit.get('gates'));n=circuit['qubits'];measure=circuit.get('measure',[])
 if not isinstance(measure,list)or any(type(x)is not int or not(0<=x<n)for x in measure) or len(set(measure))!=len(measure):raise ValueError('invalid measure list')
 return {'circuit':{'version':'qos.circuit.v1','qubits':n,'gates':r['gates'],'measure':measure.copy()},'receipt':r['receipt']}
