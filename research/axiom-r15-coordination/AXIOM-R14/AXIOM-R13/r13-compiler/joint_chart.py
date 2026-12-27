"""Proof-carrying phase/affine chart routing, nonlinear boundary preservation.

All coordinates are XOR row vectors. A phase atom lives in input coordinates
not in a fixed wire. Route atoms in one live basis, and pay the final map only
once, directly from current rows to required output rows. Compress dense row
maps via blocked equal-signature elimination, equally accounting for swaps.
No ancillas and no free relabeling.
"""
from collections import Counter, defaultdict
from itertools import combinations,product
import hashlib,json,time,random

def bits(x):
 while x:
  b=x&-x;yield b.bit_length()-1;x^=b

def xorrows(v,rows):
 z=0
 for j in bits(v):z^=rows[j]
 return z

def inv(rows):
 a=list(rows);b=[1<<i for i in range(len(rows))];n=len(a)
 for j in range(n):
  p=next(k for k in range(j,n) if a[k]>>j&1);a[p],a[j]=a[j],a[p];b[p],b[j]=b[j],b[p]
  for k in range(n):
   if k!=j and a[k]>>j&1:a[k]^=a[j];b[k]^=b[j]
 return b

def trans(rows):return [sum((1<<j) for j in range(len(rows)) if rows[j]>>i&1) for i in range(len(rows))]

def apply(gates,rows):
 a=list(rows)
 for op,u,v in gates:
  if op=='CX':a[v]^=a[u]
  elif op=='SWAP':a[v],a[u]=a[u],a[v]
  else:raise ValueError(op)
 return a

def elimination(rows,order,block=1,transpose=False,swap=False):
 # Simultaneously clear groups of pivot columns. Before each block, fuse
 # equal nonzero signatures on the unprocessed subspace by row additions.
 # Then Gaussian pivots clear these rows using at most block-width CX each.
 # Upper triangular cleanup is a separate reverse blocked sweep.
 a=trans(rows) if transpose else list(rows);n=len(a);g=[];remaining=set(order)
 def cx(i,j):a[j]^=a[i];g.append(('CX',i,j))
 def exchange(i,j):
  if swap:a[i],a[j]=a[j],a[i];g.append(('SWAP',min(i,j),max(i,j)))
  else:cx(i,j);cx(j,i);cx(i,j)
 def fuse(indices,cols):
  mask=sum(1<<j for j in cols);seen={}
  # Smallest weight representative, not a numerological ordering.
  for j in sorted(indices,key=lambda j:(a[j].bit_count(),j)):
   s=a[j]&mask
   if not s:continue
   if s in seen:cx(seen[s],j)
   else:seen[s]=j
 for off in range(0,n,block):
  cols=order[off:off+block];fuse(remaining,cols)
  for j in cols:
   if not a[j]>>j&1:
    p=min((k for k in remaining if a[k]>>j&1),key=lambda k:(a[k].bit_count(),k))
    if swap:exchange(j,p)
    else:cx(p,j)
   for k in sorted(remaining):
    if k!=j and a[k]>>j&1:cx(j,k)
   remaining.remove(j)
 # Now triangular with unit diagonal. Fuse identical block signatures
 # on the upper pass as well, but choose the latest pivot representative:
 # adding a later row to an earlier one preserves triangularity. This is
 # the dual blocked chart, not an unpaid change in wire order.
 backward=list(reversed(order));remaining=set(order);pos={j:i for i,j in enumerate(order)}
 for off in range(0,n,block):
  cols=backward[off:off+block];mask=sum(1<<j for j in cols);seen={}
  for j in sorted(remaining,key=lambda j:-pos[j]):
   v=a[j]&mask
   if v:
    if v in seen:cx(seen[v],j)
    else:seen[v]=j
  for j in cols:
   for k in sorted(remaining):
    if k!=j and a[k]>>j&1:cx(j,k)
   remaining.remove(j)
 if a!=[1<<i for i in range(n)]:raise ArithmeticError('elimination failure')
 route=g if transpose else g[::-1]
 if transpose:route=[(op,v,u) if op=='CX' else (op,u,v) for op,u,v in route]
 if apply(route,[1<<i for i in range(n)])!=list(rows):raise ArithmeticError('map construction failure')
 return route

def map_cost(g):return sum(3 if op=='SWAP' else 1 for op,*_ in g)

def linear_route(current,target,*,allow_swap=True,deep=False):
 n=len(current)
 if current==target:return []
 inverse=inv(current);q=[xorrows(v,inverse) for v in target]
 # Isolate inert rows, but never drop a row needed as a control.
 active=sorted({j for i,v in enumerate(q) if v!=1<<i for j in (i,*bits(v))})
 if len(active)<n:
  convert={j:i for i,j in enumerate(active)}
  compact=[sum(1<<convert[j] for j in bits(q[k])) for k in active]
 else:compact=q;active=list(range(n))
 m=len(active);orders=[list(range(m)),list(reversed(range(m)))]
 if deep and m>=8:orders.append(sorted(range(m),key=lambda i:(compact[i].bit_count(),i)))
 widths=(1,3,4,5,6) if m>=16 else (1,2,3) if m>=5 else (1,)
 if not deep:widths=tuple(w for w in widths if w in (1,4,5)) or (1,)
 best=None
 # Also synthesize inverse then reverse to allow blocked compression from
 # both sides. A full before/after matrix replay checks every chosen route.
 for inverse_side in (False,True) if deep and m>=8 else (False,):
  mm=inv(compact) if inverse_side else compact
  for orient in (False,True):
   for order in orders:
    for w in widths:
     for swap in (False,True) if allow_swap and w==1 else (False,):
      a=elimination(mm,order,w,orient,swap)
      if inverse_side:a=a[::-1]
      key=(map_cost(a),len(a),a)
      if best is None or key<best[0]:best=(key,a)
 route=[(op,active[u],active[v]) for op,u,v in best[1]]
 if apply(route,current)!=list(target):raise ArithmeticError('linear bridge mismatch')
 return route

def capture(n,g):
 # Exact affine phase atom representation, not a guessed polynomial.
 rows=[1<<i for i in range(n)];atoms=defaultdict(int)
 for op,*v in g:
  if op=='CX':rows[v[1]]^=rows[v[0]]
  elif op=='SWAP':rows[v[0]],rows[v[1]]=rows[v[1]],rows[v[0]]
  elif op=='P8':atoms[(op,(rows[v[0]],))]=(atoms[(op,(rows[v[0]],))]+v[1])%8
  elif op in ('CZ','CCZ'):
   k=(op,tuple(sorted(rows[i] for i in v)));atoms[k]=(atoms[k]+4)%8
  else:raise ValueError('unsupported gate in phase-affine interval:'+op)
 return rows,{k:v for k,v in atoms.items() if v}

def phase_poly(atoms):
 # Independent arithmetic certificate: P8 parity expansion and Boolean
 # product use different formulations, compare all Z8 monomial coefficients.
 p={}
 def add(m,c):
  v=(p.get(m,0)+c)%8
  if v:p[m]=v
  else:p.pop(m,None)
 for (op,masks),c in atoms.items():
  if op=='P8':
   for d,k in ((1,c),(2,-2*c),(3,4*c)):
    if k%8:
     for js in combinations(bits(masks[0]),d):add(sum(1<<j for j in js),k)
  else:
   for js in product(*(tuple(bits(m)) for m in masks)):add(sum(1<<j for j in set(js)),4)
 return p

def verify(n,source,candidate):
 a,s=capture(n,source);b,t=capture(n,candidate)
 if a!=b or phase_poly(s)!=phase_poly(t):raise ArithmeticError('phase-affine semantic mismatch')
 return {'output_rows':a,'coefficient_count':len(phase_poly(s)),'sha256':hashlib.sha256(json.dumps([a,sorted(phase_poly(s).items())],separators=(',',':')).encode()).hexdigest()}

def metrics(n,g):
 c=Counter(op for op,*_ in g);ready=defaultdict(int)
 for op,*v in g:
  wires=v[:1] if op=='P8' else v
  d=max(ready[j] for j in wires)+1
  for j in wires:ready[j]=d
 return {'native':len(g),'cx':c['CX']+3*c['SWAP'],'entanglers':c['CX']+3*c['SWAP']+c['CZ']+6*(c['CCZ']+c['CCX']),'t':sum(v[1]&1 for op,*v in g if op=='P8')+7*(c['CCZ']+c['CCX']),'ccx':c['CCX'],'weighted':sum({'CX':1,'SWAP':3,'CCX':7,'X':1,'P8':1,'CZ':1,'CCZ':7}.get(op,1)*v for op,v in c.items()),'depth':max(ready.values(),default=0)}

def route_atoms(n,target,atoms,*,mode=0,seed=0,deep=False):
 rows=[1<<i for i in range(n)];pending=dict(atoms);g=[];r=random.Random(seed)
 def emit():
  loc={v:i for i,v in enumerate(rows)}
  for k,c in sorted(pending.copy().items()):
   op,ms=k
   if all(m in loc for m in ms):
    v=[loc[m] for m in ms];g.append((op,*v,c) if op=='P8' else (op,*v));del pending[k]
 emit()
 # Every iteration picks one missing parity and computes it without
 # disturbing rows already present in its atom. Multi-start scores jointly
 # favor simultaneous phase opportunities and final output coordinates.
 while pending:
  R=inv(rows);loc={m:i for i,m in enumerate(rows)}
  wanted=Counter(m for _,ms in pending for m in ms);goal=set(target);opts=[]
  # Bound candidate search for dense large archived instances.
  rank=[]
  for k in pending:
   op,ms=k;missing=[m for m in ms if m not in loc]
   rough=sum(xorrows(m,R).bit_count()-1 for m in missing)
   rank.append((rough,len(missing),k))
  shortlist=sorted(rank)[:min(8,len(rank))]
  for rough,miss,k in shortlist:
   _,ms=k;protect={loc[m] for m in ms if m in loc}
   for m in ms:
    if m in loc:continue
    expression=xorrows(m,R);support=tuple(bits(expression))
    for t in support:
     if t in protect:continue
     # Prefer not to destroy another available needed coordinate. Protect
     # atom members guarantees progress: its span is independent.
     other=rows[t];lost=wanted.get(other,0);gain=wanted[m]
     if mode==0:key=(len(support)-1,lost,-gain,other in goal,m not in goal,t)
     elif mode==1:key=(len(support)-1 + 0.6*lost-0.4*gain +0.3*(other in goal)-0.3*(m in goal),rough,t)
     elif mode==2:key=(rough, len(support)-1 + lost-gain,other in goal,t)
     elif mode==3:key=(len(support)-1+0.2*lost-0.15*gain,r.random())
     else:key=(rough,len(support)-1+0.45*lost-0.35*gain,r.random())
     opts.append((key,k,m,t,support))
  if not opts:raise ArithmeticError('phase atom basis extension impossible')
  _,k,m,t,support=min(opts)
  others=set(support)-{t};before=len(pending)
  for _ in range(len(others)):
   a=min(others,key=lambda a:(-(wanted.get(rows[a]^rows[t],0)),a));others.remove(a)
   rows[t]^=rows[a];g.append(('CX',a,t));emit()
  # Complete the selected atom greedily while preserving all current members;
  # prevents oscillatory target choices across multiwire phase atoms.
  if k in pending:
   _,ms=k
   for m in ms:
    if m in rows:continue
    R=inv(rows);support=tuple(bits(xorrows(m,R)));protect={rows.index(v) for v in ms if v in rows}
    t=min((i for i in support if i not in protect),key=lambda t:(wanted.get(rows[t],0),rows[t] in goal,t))
    for a in support:
     if a!=t:rows[t]^=rows[a];g.append(('CX',a,t));emit()
   emit()
  if len(pending)>=before:raise ArithmeticError('phase routing failed to make progress')
 g+=linear_route(rows,target,allow_swap=False,deep=deep)
 return g

def exact_parity_expansion(atoms):
 p=defaultdict(int)
 for (op,ms),c in atoms.items():
  if op=='P8':p[ms[0]]=(p[ms[0]]+c)%8
  else:
   k=4//(1<<(len(ms)-1))
   for d in range(1,len(ms)+1):
    for vs in combinations(ms,d):
     z=0
     for v in vs:z^=v
     p[z]=(p[z]+(k if d%2 else -k))%8
 return {('P8',(m,)):c for m,c in p.items() if m and c}

def phase_optimize(n,g):
 g=[tuple(x) for x in g];target,atoms=capture(n,g);m0=metrics(n,g);best=g;bm=m0;kind='baseline';attempts=[]
 def admit(name,c):
  nonlocal best,bm,kind
  m=metrics(n,c);cert=verify(n,g,c);eligible=all(m[k]<=m0[k] for k in ('native','cx','entanglers','t','depth'))
  attempts.append({'name':name,'metrics':m,'eligible':eligible,'proof':cert['sha256']})
  if eligible and tuple(m[k] for k in ('entanglers','t','native','depth'))<tuple(bm[k] for k in ('entanglers','t','native','depth')):best,bm,kind=c,m,name
 # Normalize atom chart and recover equivalent algebraic candidates by
 # jointly routing a supported native phase representation or all parities.
 if not atoms:admit('blocked-linear',linear_route([1<<i for i in range(n)],target,allow_swap=False,deep=True))
 elif n<=128 and len(atoms)<=500:
  for name,aa in [('native',atoms),('parity',exact_parity_expansion(atoms))]:
   if name=='parity' and aa==atoms:continue
   for mode in range(5 if n<=16 else 2):
    try:admit(f'{name}-chart{mode}',route_atoms(n,target,aa,mode=mode,seed=47209+mode,deep=False))
    except (ValueError,ArithmeticError) as e:attempts.append({'name':f'{name}-chart{mode}','rejected':str(e)})
   if target!=[1<<i for i in range(n)]:
    # Reverse chart traversal: in final coordinates y=A x, transform
    # each input mask by A^-1, route to x then reverse gate ORDER only.
    # Do NOT negate phase values; the logical path passes exactly the
    # same basis states in the opposite direction.
    rev=inv(target);ar={(op,tuple(sorted(xorrows(m,rev) for m in ms))):c for (op,ms),c in aa.items()}
    for mode in range(3):
     try:admit(f'{name}-reverse{mode}',route_atoms(n,rev,ar,mode=mode,seed=89211+mode,deep=False)[::-1])
     except (ValueError,ArithmeticError) as e:attempts.append({'name':f'{name}-reverse{mode}','rejected':str(e)})
 return best,{'method':kind,'baseline':m0,'selected':bm,'attempts':attempts,'certificate':verify(n,g,best)}

def affine_blocks(n,g):
 """Compress actual reversible linear intervals between nonlinear gates.
 X gates are treated as exact affine translation, moved to interval end.
 A nonlinear boundary is never crossed without a separate proof.
 """
 out=[];trace=[];at=0
 while at<len(g):
  if g[at][0] not in ('CX','SWAP','X'):
   out.append(g[at]);at+=1;continue
  e=at
  while e<len(g) and g[e][0] in ('CX','SWAP','X'):e+=1
  block=g[at:e];rows=[1<<i for i in range(n)];constant=0
  for op,*v in block:
   if op=='X':constant^=1<<v[0]
   elif op=='CX':
    a,b=v;rows[b]^=rows[a];constant^=((constant>>a)&1)<<b
   else:
    a,b=v;rows[b],rows[a]=rows[a],rows[b];q=((constant>>a)^(constant>>b))&1;constant^=(q<<a)|(q<<b)
  if len(block)>=4:
   c=linear_route([1<<i for i in range(n)],rows,deep=True)+[('X',i) for i in bits(constant)]
   m0=metrics(n,block);m=metrics(n,c)
   if m['weighted']<m0['weighted'] or m['weighted']==m0['weighted'] and m['depth']<m0['depth']:
    out.extend(c);trace.append({'start':at,'end':e,'baseline':m0,'selected':m})
   else:out.extend(block)
  else:out.extend(block)
  at=e
 return out,trace

def materialize_swaps(g):
 return [q for op,*v in g for q in ([('CX',v[0],v[1]),('CX',v[1],v[0]),('CX',v[0],v[1])] if op=='SWAP' else [(op,*v)])]

def simulate(g,x):
 p=0
 for op,*v in g:
  if op=='CX':x^=((x>>v[0])&1)<<v[1]
  elif op=='CCX':x^=((x>>v[0])&(x>>v[1])&1)<<v[2]
  elif op=='SWAP':a,b=v;q=((x>>a)^(x>>b))&1;x^=(q<<a)|(q<<b)
  elif op=='X':x^=1<<v[0]
  elif op=='P8':p+=v[1]*(x>>v[0]&1)
  elif op in ('CZ','CCZ'):p+=4*all(x>>i&1 for i in v)
  else:raise ValueError(op)
 return x,p%8

def mixed_optimize(n,g):
 """Use a joint phase/linear interval as an exact monomial-unitary rewrite
 within arbitrary CCX/X boundaries. The local certificate holds for every
 ancilla state, not just initialized zero. For small inputs, independently
 replay the complete source and selected gate lists on every basis input.
 """
 g=[tuple(q) for q in g];width=max([n]+[1+max(v[:1] if op=='P8' else v) for op,*v in g]);out=[];trace=[];j=0;allow={'CX','SWAP','P8','CZ','CCZ'}
 while j<len(g):
  if g[j][0] not in allow:out.append(g[j]);j+=1;continue
  e=j
  while e<len(g) and g[e][0] in allow:e+=1
  if e-j>=4:
   c,rec=phase_optimize(width,g[j:e]);out+=c;trace.append({'start':j,'end':e,**rec})
  else:out+=g[j:e]
  j=e
 m0=metrics(width,g);m=metrics(width,out)
 if not all(m[k]<=m0[k] for k in ('native','cx','entanglers','t','depth')):out=g;m=m0
 checks=0
 if n<=12:
  for x in range(1<<n):
   if simulate(g,x)!=simulate(out,x):raise ArithmeticError('full monomial basis mismatch')
   checks+=1
 return out,{'method':'mixed-intervals' if out!=g else 'unsupported retained','baseline':m0,'selected':m,'intervals':trace,'full_input_basis_checks':checks,'proof_scope':'each replaced interval exact on all wires; full initialized input basis checks for n<=12'}

def accesses(g):
 op,*v=g
 if op=='X':return frozenset(),frozenset(v)
 if op in ('CX','CCX'):return frozenset(v[:-1]),frozenset(v[-1:])
 if op=='SWAP':return frozenset(v),frozenset(v)
 raise ValueError(op)

def commute(a,b):
 # Both update targets by XOR of read-only controls. Shared write targets
 # commute for XOR updates, but not a SWAP (arbitrary variable exchange).
 ra,wa=accesses(a);rb,wb=accesses(b)
 if a[0]=='SWAP' or b[0]=='SWAP':return not ((ra|wa)&(rb|wb))
 return not (wa&rb or wb&ra)

def float_affine(g,*,limit=4096):
 """Sound nonlinear-boundary crossing by retained dependency closure.
 An affine gate can float right through CCX only if semantic read/write
 overlap guarantees commutation. If a must-flush predecessor conflicts
 with an older gate, that older gate is included in the flush closure.
 This realizes a dependency-constrained linear chart, not gate deletion.
 """
 pending=[];out=[];moved=0
 for q0 in g:
  q=tuple(q0)
  if q[0] in ('CX','SWAP','X'):
   pending.append(q)
   if len(pending)>=limit:out+=pending;pending=[]
   continue
  if q[0]!='CCX':raise ValueError('unsupported nonlinear boundary')
  must=[];keep=[]
  for p in reversed(pending):
   if not commute(p,q) or any(not commute(p,k) for k in must):must.append(p)
   else:keep.append(p)
  out+=must[::-1];out.append(q);pending=keep[::-1];moved+=len(keep)
 out+=pending
 return out,moved

def reversible_portfolio(n,g):
 g=[tuple(q) for q in g];m0=metrics(n,g);best=g;bm=m0;trace=[]
 for name,c,moved in [('block',g,0),('right-float',*float_affine(g)),('left-float',g[::-1],0)]:
  if name=='left-float':c,moved=float_affine(c);c=c[::-1]
  c,t=affine_blocks(n,c);m=metrics(n,c)
  trace.append({'method':name,'moved_gate_boundary_pairs':moved,'metrics':m,'intervals':t})
  # Retain exact CCX count and lower weighted gate cost; choose depth tie.
  if m['ccx']==m0['ccx'] and (m['weighted'],m['depth'])<(bm['weighted'],bm['depth']):best,bm=c,m
 return best,trace
