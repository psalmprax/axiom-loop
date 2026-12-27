"""Joint reversible control/target chart discovery with bounded trace memory.

Exact square-free GF(2) quadratic coefficients, including linear terms
induced by control substitutions. Every change of basis is paid twice.
"""
from itertools import combinations
from collections import defaultdict,Counter
import hashlib,json,time
from axiom_loop.quantum import symbolic_reversible_designer as r6,reversible_designer as local
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
from parity_portfolio import ccx_blocks

def digest(x):return hashlib.sha256(json.dumps(x,separators=(',',':'),sort_keys=True).encode()).hexdigest()

class Chart:
 def __init__(self,nc,nt):
  self.nc=nc;self.nt=nt;self.monos=[(i,) for i in range(nc)]+list(combinations(range(nc),2));self.index={m:i for i,m in enumerate(self.monos)};self.weights=[1]*nc+[7]*(len(self.monos)-nc);self.control_moves={}
  for u in range(nc):
   for v in range(nc):
    if u==v:continue
    mapping=[(u,v)]
    for w in range(nc):
     if w==u:continue
     a=self.index[tuple(sorted((u,w)))];b=v if w==v else self.index[tuple(sorted((v,w)))];mapping.append((a,b))
    self.control_moves[u,v]=tuple(mapping)
 def cost(self,c):return sum(w*x.bit_count() for w,x in zip(self.weights,c))
 def ccx(self,c):return sum(x.bit_count() for x in c[self.nc:])
 def emit(self,c,ctrl,tgt):return [('CX' if len(m)==1 else 'CCX',*(ctrl[i] for i in m),tgt[t]) for m,v in zip(self.monos,c) for t in r6.bits(v)]
 def transform(self,c,move):
  mode,u,v=move;d=list(c)
  if mode=='c':
   for a,b in self.control_moves[u,v]:d[b]^=c[a]
  else:
   for k,x in enumerate(c):
    if x>>u&1:d[k]^=1<<v
  return tuple(d)
 def moves(self,c,*,top=6):
  # A control shear changes distinct target monomials, hence costs sum
  # exactly. Source symbols never occur in the destination (u absent).
  out=[];active=[False]*self.nc
  for m,v in zip(self.monos,c):
   if v:
    for i in m:active[i]=True
  for (u,v),mapping in self.control_moves.items():
   if not active[u] or not active[v]:continue
   gain=0;delta={}
   for a,b in mapping:
    if c[a]:delta[b]=delta.get(b,0)^c[a]
   for b,vv in delta.items():gain+=self.weights[b]*(c[b].bit_count()-(vv^c[b]).bit_count())
   out.append((gain-2,('c',u,v)))
  # Weighted row intersections: linear and quadratic bits separately.
  rows=[0]*self.nt
  for k,v in enumerate(c):
   for t in r6.bits(v):rows[t]|=1<<k
  low=(1<<self.nc)-1
  def wt(x):return (x&low).bit_count()+7*(x>>self.nc).bit_count()
  nonzero=[t for t,v in enumerate(rows) if v]
  for u in nonzero:
   for v in nonzero:
    if u!=v:out.append((wt(rows[v])-wt(rows[u]^rows[v])-2,('t',u,v)))
  return sorted(out,key=lambda x:(-x[0],x[1]))[:top],len(out)

def encode(g,ctrl,tgt):
 ch=Chart(len(ctrl),len(tgt));ci={x:i for i,x in enumerate(ctrl)};ti={x:i for i,x in enumerate(tgt)};c=[0]*len(ch.monos)
 for op,*q in g:
  if op not in ('CX','CCX'):raise ValueError('unsupported block')
  m=tuple(sorted(ci[i] for i in q[:-1]));c[ch.index[m]]^=1<<ti[q[-1]]
 return ch,tuple(c)

class SearchMemory:
 """Strictly fingerprinted exact local structure and bounded failed traces.

 Cache reuses only same control/target dimensions, columns and search
 budget. Cost ordering is exact immediate net reduction, not positional
 constants. States reached via coordinate sequences are deduplicated
 retaining shorter physical transforms. A cached miss is NOT a global
 optimality certificate; it means no win at this fixed budget.
 """
 def __init__(self):self.cache={};self.hits=0;self.misses=0;self.negative_hits=0
 def search(self,ch,c,*,depth=8,beam=3,branch=6):
  key=(ch.nc,ch.nt,c,depth,beam,branch);f=digest([ch.nc,ch.nt,c,depth,beam,branch]);initial=ch.cost(c);ic=ch.ccx(c)
  if key in self.cache:
   self.hits+=1;res=self.cache[key]
   if not res['moves']:self.negative_hits+=1
   return {**res,'cache_hit':True}
  self.misses+=1;best=(initial,ic,(),c);front=[(c,())];seen={c:0};trace=[];evaluated=0
  for step in range(depth):
   nxt=[];counts=Counter();examples=[]
   for state,path in front:
    ranked,n=ch.moves(state,top=branch);evaluated+=n
    for gain,move in ranked:
     d=ch.transform(state,move);p=path+(move,);cost=ch.cost(d)+2*len(p);ccx=ch.ccx(d);actual=ch.cost(state)-ch.cost(d)-2
     if actual!=gain:raise ArithmeticError('incremental score mismatch')
     if seen.get(d,10**9)<=len(p):counts['duplicate']+=1;continue
     seen[d]=len(p);counts['new']+=1
     if ccx<=ic and (cost,ccx,len(p))<(best[0],best[1],len(best[2])) and cost<initial:best=(cost,ccx,p,d);counts['incumbent']+=1
     if len(examples)<12:examples.append({'move':move,'gain':gain,'cost':cost,'ccx':ccx,'signature':digest(d)})
     # Permit temporary non-improvement (up to two physical CXs) so
     # exact two-step complementarity is not discarded by greedy R11.
     if cost<=initial+2:nxt.append((cost,ccx,p,d))
     else:counts['bounded_cost']+=1
   trace.append({'step':step,'frontier':len(front),'counts':dict(counts),'examples':examples})
   if not nxt:break
   nxt.sort(key=lambda x:(x[0],x[1],x[2]));front=[(d,p) for _,_,p,d in nxt[:beam]]
  res={'signature':f,'initial_cost':initial,'final_cost':best[0],'initial_ccx':ic,'final_ccx':best[1],'moves':best[2],'columns':best[3],'states':len(seen),'exact_moves_ranked':evaluated,'trace':trace,'cache_hit':False};self.cache[key]=res;return res

def emit_transform(path,ctrl,tgt):
 # For a control substitution x_old=Cx_new, inversion from original
 # x to new x is reverse of the sequence of substitutions' actual gates.
 # Successive substitutions f(Ax) then f(A B x) require input B^-1 A^-1
 # as a matrix product, i.e. sequence A then B. Target rows transform
 # as L_new=L_step L_old, same forward gate order. Controls and targets
 # commute, so emit all recorded moves in order, then reverse at output.
 return [('CX',ctrl[v],ctrl[u]) if k=='c' else ('CX',tgt[u],tgt[v]) for k,u,v in path]

def optimize_block(g,mem,**budgets):
 ctrl=sorted({i for op,*q in g for i in q[:-1]});tgt=sorted({q[-1] for op,*q in g})
 if set(ctrl)&set(tgt):raise ValueError('noncommuting block')
 if len(ctrl)<2 or not tgt:return g,None
 ch,c=encode(g,ctrl,tgt);r=mem.search(ch,c,**budgets);P=emit_transform(r['moves'],ctrl,tgt);out=P+ch.emit(r['columns'],ctrl,tgt)+P[::-1]
 return out,r

def optimize_windows(n,g,mem,**budgets):
 out=[];at=0;trace=[]
 for i,j in ccx_blocks(g):
  if j-i<2:continue
  cand,r=optimize_block(g[i:j],mem,**budgets)
  if r is not None:trace.append({'start':i,'end':j,**r})
  if local.score(n,cand)<local.score(n,g[i:j]):out.extend(g[at:i]);out.extend(cand);at=j
 return out+g[at:],trace

def compile_structural(n,source,incumbent,*,memory=None,depth=8,beam=3,branch=6,coordinate_budget=4):
 start=time.perf_counter();source=r6.canonical(n,source);inc=r6.canonical(n,incumbent);proof=verify_symbolic_reversible_synthesis(n,source,inc);m0=local.metrics(n,inc);best=inc;kind='R11';mem=memory if memory is not None else SearchMemory();rows=[];budgets={'depth':depth,'beam':beam,'branch':branch};candidates=[]
 if not 1<=depth<=16 or not 1<=beam<=8 or not 1<=branch<=16 or not 1<=coordinate_budget<=12:raise ValueError('structural search limits')
 def compare(name,c,trace):
  nonlocal proof,best,kind
  m=local.metrics(n,c);eligible=m['ccx']<=m0['ccx'] and m['weighted_cost']<m0['weighted_cost'];r={'route':name,'metrics':m,'eligible':eligible,'trace':trace}
  if eligible and local.score(n,c)<local.score(n,best):
   cert=verify_symbolic_reversible_synthesis(n,source,c);proof=cert;best=c;kind=name;r['certificate']=cert
  rows.append(r)
 for label,g in [('source',source),('incumbent',inc)]:
  c,t=optimize_windows(n,g,mem,**budgets);compare('window-'+label,c,t)
 pol,stats=r6.propagate(n,source)
 if stats['degree']<=2:
  a=r6.vector_coefficients(pol);rows0=r6.polar_rows(a,n);fr,sk,sc=r6.source_frames(n,source,rows0)
  for k,(v,neg) in enumerate(r6.basis_variants(a,rows0,n,fr)):
   if k>=coordinate_budget:break
   if neg is not None:rows.append({'route':'radical','rejected':neg});continue
   p,f,C,h=v
   try:
    g,w=r6.candidate(a,n,p,f,C,h,linear_skeleton=sk,skeleton_cols=sc);j=w['linear_prefix_gates'];l=w['linear_suffix_gates'];pre=g[:j];suf=g[-l:] if l else [];mid=g[j:-l] if l else g[j:]
    if len(mid)<2:continue
    c,t=optimize_block(mid,mem,**budgets);candidate=pre+c+suf;compare('radical-joint',candidate,{'coordinate':k,'search':t})
    from apedp_dyn.vqc_rewrite_verifier import verify_rewrite
    rewrite=r6.vp.rewrite(n,candidate,lookback=64);verify_rewrite(rewrite);cand2=rewrite['selected']+r6.materialized_permutation(rewrite['output_permutation']);compare('radical-joint+rewrite',cand2,{'coordinate':k,'search_signature':t['signature'] if t else None})
   except (ValueError,r6.SymbolicLimit) as e:rows.append({'route':'radical','rejected':str(e)})
 return {'status':'IMPROVED' if best!=inc else 'RETAINED','n':n,'baseline':inc,'selected':best,'baseline_metrics':m0,'selected_metrics':local.metrics(n,best),'kind':kind,'certificate':proof,'attempts':rows,'elapsed_s':time.perf_counter()-start,'cache':{'hits':mem.hits,'negative_hits':mem.negative_hits,'misses':mem.misses,'entries':len(mem.cache)}}
