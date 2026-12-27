"""R15 paid simultaneous parity bank and rectangular control geometry.

For independent parity rows M (k by n), choose k pivot wires P such that
M_P=B is invertible. Keep nonpivot coordinates unchanged; compute all k
rows on pivots using B and a rectangular XOR map C. Emit phase bank in one
layer and exactly reverse the full coordinate circuit. No ancillas, unpaid
maps, or wire relabeling. Rectangular synthesis shares parity walk paths
within disjoint control blocks, with actual CNOT accounting.
"""
from collections import defaultdict,Counter
from itertools import combinations
from functools import lru_cache
import random,time,json,hashlib
from joint_chart import inv,apply,linear_route,metrics,capture,verify,materialize_swaps,trans,xorrows,bits

def rank(rows):
 b={}
 for x in rows:
  while x:
   k=x.bit_length()-1
   if k in b:x^=b[k]
   else:b[k]=x;break
 return len(b)

def columns(rows,n):return [sum(1<<j for j,m in enumerate(rows) if m>>i&1) for i in range(n)]

def pivot_columns(cols,k,order):
 basis={};P=[]
 for i in order:
  v=cols[i]
  while v:
   j=v.bit_length()-1
   if j in basis:v^=basis[j]
   else:basis[j]=v;P.append(i);break
  if len(P)==k:break
 if len(P)!=k:raise ValueError('dependent parity masks')
 return P

def matched_rows(rows,P,mode=0):
 # Perfect pivot-to-row matching with nonzero B diagonal. Full-rank B
 # implies a perfect matching; choose a legal row order without swapping
 # physical wires for free. Row order is a phase-bank assignment only.
 match={};k=len(P)
 def place(i,seen):
  choices=[j for j,p in enumerate(P) if rows[i]>>p&1];choices.sort(key=lambda j:((j-i)%k if mode else j,j))
  for j in choices:
   if j in seen:continue
   seen.add(j)
   if j not in match or place(match[j],seen):match[j]=i;return True
  return False
 order=sorted(range(k),key=lambda i:(sum((rows[i]>>p)&1 for p in P),i))
 for i in order:
  if not place(i,set()):raise ArithmeticError('matching obstruction')
 return [match[j] for j in range(k)]

def project(m,coords):return sum(1<<i for i,j in enumerate(coords) if m>>j&1)

def hdist(a,b):return (a^b).bit_count()

@lru_cache(maxsize=65536)
def tour(start,items):
 """Minimum reversible parity walk for <=6 states (Held-Karp), otherwise
 bounded nearest-neighbor and two-opt; start=end. No implicit edge costs.
 """
 items=tuple(m for m in items if m!=start);m=len(items)
 if not m:return 0,()
 if m<=6:
  DP={(1<<j,j):(hdist(start,a),(a,)) for j,a in enumerate(items)}
  for S in range(1,1<<m):
   for j in range(m):
    if (S,j) not in DP:continue
    cost,path=DP[S,j]
    for i in range(m):
     if S>>i&1:continue
     key=(S|(1<<i),i);v=(cost+hdist(items[j],items[i]),path+(items[i],))
     if key not in DP or v<DP[key]:DP[key]=v
  return min((v[0]+hdist(items[j],start),v[1]) for (S,j),v in DP.items() if S==(1<<m)-1)
 rem=set(items);path=[];at=start
 while rem:
  q=min(rem,key=lambda m:(hdist(at,m),m));path.append(q);rem.remove(q);at=q
 route=[start]+path+[start]
 for _ in range(5):
  best=None
  for i in range(1,len(route)-2):
   for j in range(i+1,len(route)-1):
    gain=hdist(route[i-1],route[i])+hdist(route[j],route[j+1])-hdist(route[i-1],route[j])-hdist(route[i],route[j+1])
    if gain>0 and (best is None or gain>best[0]):best=(gain,i,j)
  if best is None:break
  _,i,j=best;route[i:j+1]=route[i:j+1][::-1]
 return sum(hdist(a,b) for a,b in zip(route,route[1:])),tuple(route[1:-1])

def group_route(ctrl,patterns,seed=0,mode=0):
 """One control block: every phase-bank target receives its required
 parity. For a pivot, walk masks containing that pivot, preserving other
 controls; after all consumers, return to its singleton identity. Groups
 share each computed pattern across all target outputs, paying fanout CX.
 """
 h=len(ctrl);direct=[('CX',ctrl[i],t) for m,T in sorted(patterns.items()) for t in T for i in bits(m)];best=direct;r=random.Random(seed)
 ms=list(patterns)
 orders=[sorted(ms,key=lambda m:(m.bit_count(),m)),sorted(ms,key=lambda m:(-m.bit_count(),m)),sorted(ms,key=lambda m:(-len(patterns[m]),m))]
 if mode:
  for _ in range(2):q=ms[:];r.shuffle(q);orders.append(q)
 for order in orders:
  groups=[[] for _ in range(h)]
  # Assign to whichever pivot incurs least additional walk cost. The
  # singleton target pattern can always be emitted at zero local cost.
  for m in order:
   i=min(bits(m),key=lambda i:(tour(1<<i,tuple(sorted(groups[i]+[m])))[0]-tour(1<<i,tuple(sorted(groups[i])))[0],-len(groups[i]),i));groups[i].append(m)
  out=[]
  for i,grp in enumerate(groups):
   if not grp:continue
   at=1<<i
   if at in patterns and at in grp:out.extend(('CX',ctrl[i],t) for t in patterns[at]);
   _,path=tour(at,tuple(sorted(grp)))
   for m in path+(1<<i,):
    out.extend(('CX',ctrl[j],ctrl[i]) for j in bits(at^m));at=m
    if m!=(1<<i):out.extend(('CX',ctrl[i],t) for t in patterns[m])
  if len(out)<len(best):best=out
 return best

def weave(blocks,n):
 # Distinct blocks have disjoint control registers and share only XOR-write
 # targets, so interleaving preserves semantic equivalence. Greedy ready
 # scheduling respects *each block's* gate order, not an unpaid parallelism.
 ready=[0]*n;idx=[0]*len(blocks);out=[]
 while True:
  q=[]
  for k,g in enumerate(blocks):
   i=idx[k]
   if i<len(g):
    op,a,b=g[i];q.append((max(ready[a],ready[b])+1,k,op,a,b))
  if not q:break
  d,k,op,a,b=min(q);idx[k]+=1;ready[a]=ready[b]=d;out.append((op,a,b))
 return out

def block_orders(C,controls,r,mode):
 cols=columns(C,len(controls));n=len(controls)
 if mode==0:return list(range(n))
 if mode==1:return sorted(range(n),key=lambda j:(cols[j].bit_count(),cols[j],j))
 if mode==2:
  rem=set(range(n));out=[]
  while rem:
   j=min(rem,key=lambda j:(hdist(cols[j],cols[out[-1]]) if out else 0,j));out.append(j);rem.remove(j)
  return out
 order=list(range(n));r.shuffle(order);return order

def rect_route(C,P,Q,n,*,seed=0,cheap=False):
 """P target pivots, Q disjoint source controls. C row masks in Q coords.
 Partition source wires by geometric signatures; within each block share
 requested parity states. Compete against direct, always pay all CNOTs.
 """
 direct=[('CX',Q[j],p) for p,v in zip(P,C) for j in bits(v)];best=direct;bm=metrics(n,best);r=random.Random(seed)
 for order_mode in ((0,1,2) if cheap else (0,1,2,3,4)):
  order=block_orders(C,Q,r,order_mode)
  for w in ((3,4) if cheap else (3,4,5,6)):
   blocks=[]
   for a in range(0,len(Q),w):
    js=order[a:a+w];pat=defaultdict(list)
    for p,v in zip(P,C):
     mask=project(v,js)
     if mask:pat[mask].append(p)
    blocks.append(group_route([Q[j] for j in js],pat,seed+order_mode+w,0))
   g=weave(blocks,n);m=metrics(n,g)
   if (m['cx'],m['depth'])<(bm['cx'],bm['depth']):best,bm=g,m
 return best

def bank_candidate(n,parities,P,*,seed=0,order_mode=0,cheap=False):
 masks=list(parities);Q=[j for j in range(n) if j not in P];assign=matched_rows(masks,P,order_mode);M=[masks[i] for i in assign];B=[project(m,P) for m in M];C=[project(m,Q) for m in M];k=len(P)
 # B may be dense even though input parities are sparse. Try B before or
 # after source dependency injection; both exactly equal the same chart.
 U=materialize_swaps(linear_route([1<<j for j in range(k)],B,allow_swap=False,deep=False));U=[(op,P[a],P[b]) for op,a,b in U]
 g1=U+rect_route(C,P,Q,n,seed=seed,cheap=cheap)
 D=[xorrows(v,C) for v in inv(B)];g2=rect_route(D,P,Q,n,seed=seed+1,cheap=cheap)+U
 G=min((g1,g2),key=lambda g:(metrics(n,g)['cx'],metrics(n,g)['depth']))
 arrived=apply(G,[1<<j for j in range(n)])
 if any(arrived[j]!=v for j,v in zip(P,M)) or any(arrived[j]!=1<<j for j in Q):raise ArithmeticError('paid chart mismatch')
 phase=[('P8',p,parities[m]) for p,m in zip(P,M)]
 return G+phase+G[::-1],{'pivot_wires':P,'parity_assignment':M,'chart_size':len(G),'orientation':'B-first' if G==g1 else 'B-last','rectangular_costs':[len(g1)-len(U),len(g2)-len(U)]}

def optimize_bank(n,g,*,seed=150019,search=12):
 g=[tuple(q) for q in g];rows,atoms=capture(n,g);p={ms[0]:c for (op,ms),c in atoms.items() if op=='P8'};m0=metrics(n,g);best=g;bm=m0;trace=[]
 if rows!=[1<<i for i in range(n)] or len(p)!=len(atoms) or not p or rank(p)!=len(p):return g,{'method':'retained: nonindependent or nonparity','baseline':m0,'selected':m0,'trace':[]}
 k=len(p);cols=columns(list(p),n);r=random.Random(seed);orders=[list(range(n)),list(reversed(range(n))),sorted(range(n),key=lambda i:(cols[i].bit_count(),i)),sorted(range(n),key=lambda i:(-cols[i].bit_count(),i))]
 for _ in range(search):o=list(range(n));r.shuffle(o);orders.append(o)
 seen=set();method='R14'
 for i,order in enumerate(orders):
  P=sorted(pivot_columns(cols,k,order));key=tuple(P)
  if key in seen:continue
  seen.add(key)
  c,det=bank_candidate(n,p,P,seed=seed+i,cheap=True);m=metrics(n,c);verify(n,g,c)
  eligible=all(m[z]<=m0[z] for z in ('cx','native','entanglers','depth','t'));trace.append({'id':i,'metrics':m,'eligible':eligible,**det})
  if eligible and (m['cx'],m['depth'])<(bm['cx'],bm['depth']):best,bm,method=c,m,f'bank-{i}'
 # Refine the three cheapest tested chart candidates using broader block
 # order/width search; every refinement gets a fresh exact certificate.
 for cand in sorted(trace,key=lambda z:(z['metrics']['cx'],z['metrics']['depth']))[:3]:
  P=cand['pivot_wires'];c,det=bank_candidate(n,p,P,seed=seed+100+cand['id'],cheap=False);m=metrics(n,c);verify(n,g,c)
  eligible=all(m[z]<=m0[z] for z in ('cx','native','entanglers','depth','t'));trace.append({'id':cand['id'],'refined':True,'metrics':m,'eligible':eligible,**det})
  if eligible and (m['cx'],m['depth'])<(bm['cx'],bm['depth']):best,bm,method=c,m,f'bank-refined-{cand["id"]}'
 return best,{'method':method,'baseline':m0,'selected':bm,'trace':trace,'certificate':verify(n,g,best)}

def selective_route(n,p,*,seed=0,mode=0,block=3,restore_deep=False):
 """Selective quotient elimination: rows here are *unemitted* phase
 functionals expressed in the live coordinates. Duplicate column signatures
 on a chosen subspace allow one physical CX to clear many row constraints.
 A singleton row is emitted and removed immediately, releasing its pivot.
 Nonphase output rows are unconstrained until the final exact restoration.
 """
 r=random.Random(seed);pending=dict(p);expr={m:m for m in p};rows=[1<<i for i in range(n)];g=[];ops=[];trace={'block_fusions':0,'pivot_steps':0}
 def emit():
  for m,v in sorted(expr.copy().items()):
   if v.bit_count()==1:
    j=v.bit_length()-1
    if rows[j]!=m:raise ArithmeticError('live phase coordinate mismatch')
    g.append(('P8',j,pending.pop(m)));del expr[m]
 def cx(a,b):
  if a==b:raise ArithmeticError('self addition')
  rows[b]^=rows[a];q=('CX',a,b);g.append(q);ops.append(q)
  for m,v in expr.items():
   if v>>b&1:expr[m]=v^(1<<a)
  emit()
 emit()
 while expr:
  # Block selection based on current Hamming geometry, not original target
  # labels. Fuse columns with identical signatures on selected phase rows.
  ms=sorted(expr,key=lambda m:(expr[m].bit_count(),m));chosen=ms[:1]
  if block>1 and len(ms)>1:
   rem=ms[1:];anchor=expr[chosen[0]]
   if mode%4==0:rem.sort(key=lambda m:(hdist(expr[m],anchor),m))
   elif mode%4==1:rem.sort(key=lambda m:(-((expr[m]&anchor).bit_count()),expr[m].bit_count(),m))
   elif mode%4==2:r.shuffle(rem)
   chosen+=rem[:block-1]
  if len(chosen)>1:
   groups=defaultdict(list)
   for j in range(n):
    signature=sum(1<<i for i,m in enumerate(chosen) if expr[m]>>j&1)
    if signature:groups[signature].append(j)
   for sig,C in sorted(groups.items(),key=lambda z:(-int(z[0]).bit_count(),z[0])):
    if len(C)<2 or sig.bit_count()<2:continue
    # One column donor b stays; for each other column a, CX(a,b)
    # eliminates the equal selected signature at a. Prefer columns whose
    # full signatures overlap, limiting cost growth in unselected rows.
    full=columns(list(expr.values()),n)
    b=min(C,key=lambda j:(sum((full[k]^full[j]).bit_count() for k in C if k!=j),j))
    for a in C:
     if a==b:continue
     # If a selected row was emitted during prior fusion, this operation
     # remains a sound chart change; skip if no strict useful signature.
     gain=sum((1 if v>>a&1 else -1) for v in expr.values() if v>>b&1)
     shared=sum(1 for m in chosen if m in expr and (expr[m]>>a&1) and (expr[m]>>b&1))
     if shared>=2 and gain>=(-1 if mode%4==2 else 0):cx(a,b);trace['block_fusions']+=1
   if not expr:break
  # Compute a row using the pivot and order with strongest exact downstream
  # constraint-weight potential. All costs include the final restoration.
  candidates=[]
  for m in sorted(expr,key=lambda m:(expr[m].bit_count(),m))[:min(6,len(expr))]:
   v=expr[m];support=list(bits(v))
   for b in support:
    toggled=v^(1<<b);affected=[w for m2,w in expr.items() if m2!=m and w>>b&1]
    delta=sum((w^toggled).bit_count()-w.bit_count() for w in affected)
    changed_single=sum((w^toggled).bit_count()==1 for w in affected)
    if mode%4==0:key=(len(support)-1+0.25*delta-2*changed_single,len(support),m,b)
    elif mode%4==1:key=(len(support)-1+0.5*delta-2*changed_single,len(support),m,b)
    elif mode%4==2:key=(len(support)-1+0.35*delta-2*changed_single+r.random()*0.4,len(support),m,b)
    else:key=(len(support)-1+0.15*delta-2*changed_single, len(support),m,b)
    candidates.append((key,m,b,support))
  _,m,b,support=min(candidates);remaining=set(support)-{b};trace['pivot_steps']+=1
  while remaining:
   # Prefer intermediate parity opportunities and low live expression weight.
   a=min(remaining,key=lambda a:(-sum((w^(1<<a)).bit_count()==1 for w in expr.values() if w>>b&1),-sum((1 if w>>a&1 else -1) for w in expr.values() if w>>b&1),a));remaining.remove(a);cx(a,b)
 # If no future constraints, restore the original coordinate map; compare
 # exact reversal and a paid alternative linear synthesis. Preserve no free
 # output permutation, and compare the final depth as well as gate count.
 suffix=[ops[::-1]]
 if len(ops)>8:
  suffix.append(materialize_swaps(linear_route(rows,[1<<j for j in range(n)],allow_swap=False,deep=restore_deep)))
 out=min((g+s for s in suffix),key=lambda q:(metrics(n,q)['cx'],metrics(n,q)['depth']))
 trace['forward_cx']=len(ops);trace['restore_cx']=metrics(n,out)['cx']-len(ops)
 return out,trace

def optimize_selective(n,g,*,seed=150019,search=8):
 g=[tuple(q) for q in g];rows,atoms=capture(n,g);p={ms[0]:c for (op,ms),c in atoms.items() if op=='P8'};m0=metrics(n,g);best=g;bm=m0;trace=[]
 if rows!=[1<<i for i in range(n)] or len(p)!=len(atoms) or not p:return g,{'method':'retained: nonparity','baseline':m0,'selected':m0,'trace':[]}
 method='R14'
 for i in range(search):
  c,t=selective_route(n,p,mode=i%4,block=(1,2,3,4,5,6,3,4)[i%8],seed=seed+i,restore_deep=False);m=metrics(n,c);verify(n,g,c)
  eligible=all(m[z]<=m0[z] for z in ('cx','native','entanglers','depth','t'));trace.append({'id':i,'metrics':m,'eligible':eligible,**t})
  if eligible and (m['cx'],m['depth'])<(bm['cx'],bm['depth']):best,bm,method=c,m,f'selective-{i}'
 return best,{'method':method,'baseline':m0,'selected':bm,'trace':trace,'certificate':verify(n,g,best)}
