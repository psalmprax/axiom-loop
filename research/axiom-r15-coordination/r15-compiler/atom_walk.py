"""Bounded graph walk over live GF(2) bases and unvisited native phase atoms.
Each edge is an actual CX row addition; visit a phase atom only when all
its masks coexist as physical rows. Search state includes remaining atoms,
not just coordinate basis. Exact proof checks output chart and Z8 polynomial.
"""
from collections import defaultdict
from itertools import combinations
import random,time
from joint_chart import capture,verify,metrics,exact_parity_expansion,linear_route,materialize_swaps
from phase_bank import optimize_selective,optimize_bank

def route(n,atoms,base_cx,*,beam=256,mode=0):
 I=tuple(1<<j for j in range(n));items=sorted(atoms.items());k=len(items);allbits=(1<<k)-1
 masks=sorted({m for (op,ms),c in items for m in ms});ix={v:i for i,v in enumerate(masks)};am=[sum(1<<ix[v] for v in ms) for (op,ms),c in items];lookup={m:1<<i for m,i in ix.items()};mask_need=[0]*(1<<k) if k<=16 else None
 if mask_need is not None:
  for i in range(1,len(mask_need)):
   b=i&-i;mask_need[i]=mask_need[i^b]|am[b.bit_length()-1]
 def need(p):
  if mask_need is not None:return mask_need[p]
  q=0
  while p:
   b=p&-p;q|=am[b.bit_length()-1];p^=b
  return q
 def visit(rows,p):
  present=0
  for v in rows:present|=lookup.get(v,0)
  q=p
  while q:
   b=q&-q;i=b.bit_length()-1;q^=b
   if am[i]&present==am[i]:p^=b
  return p,present
 def h(rows,p,present):
  miss=(need(p)&~present).bit_count();wrong=sum(a!=b for a,b in zip(rows,I));return max(miss,wrong),miss,wrong
 def materialize(path):
  rows=list(I);p=allbits;g=[]
  def emit():
   nonlocal p
   q,_=visit(rows,p);d=p^q;p=q;loc={v:i for i,v in enumerate(rows)}
   while d:
    b=d&-d;i=b.bit_length()-1;d^=b;(op,ms),c=items[i];v=tuple(loc[m] for m in ms);g.append((op,*v,c) if op=='P8' else (op,*v))
  emit()
  for a,b in path:rows[b]^=rows[a];g.append(('CX',a,b));emit()
  if p or tuple(rows)!=I:raise ArithmeticError('walk terminal')
  return g
 p0,pres=visit(I,allbits);front=[(I,p0,())];seen={(I,p0):0};best=None;expanded=0;states=1
 for d in range(base_cx+1):
  nxt={};limit=base_cx if best is None else best[0]
  for rows,p,path in front:
   if not p:
    if rows==I:
     q=materialize(path);m=metrics(n,q);key=(m['cx'],m['depth'],q)
     if best is None or key<best[1]:best=(m['cx'],key,q)
     continue
    if sum(a!=b for a,b in zip(rows,I))+d<=limit:
     suffix=materialize_swaps(linear_route(list(rows),list(I),allow_swap=False,deep=False));qpath=path+tuple((a,b) for op,a,b in suffix)
     if len(qpath)<=limit:
      q=materialize(qpath);m=metrics(n,q);key=(m['cx'],m['depth'],q)
      if best is None or key<best[1]:best=(m['cx'],key,q)
    continue
   if d==limit:continue
   expanded+=1
   for a in range(n):
    for b in range(n):
     if a==b or path and path[-1]==(a,b):continue
     rr=list(rows);rr[b]^=rr[a];rr=tuple(rr);pp,present=visit(rr,p);hh,miss,wrong=h(rr,pp,present)
     if d+1+hh>limit:continue
     state=(rr,pp);cost=d+1
     if seen.get(state,10**9)<cost:continue
     # Multiple phase paths to same coordinate state may differ in depth;
     # keep first deterministic path within a bounded beam, never claim optimal.
     if state in nxt:continue
     seen[state]=cost;states+=1
     if mode==0:key=(hh,pp.bit_count(),miss,wrong,rr)
     elif mode==1:key=(miss+wrong/2,pp.bit_count(),hh,rr)
     else:key=(pp.bit_count(),hh,wrong,miss,rr)
     nxt[state]=(key,path+((a,b),))
  if not nxt:break
  ordered=sorted(nxt.items(),key=lambda z:z[1][0])[:beam];front=[(rr,pp,t[1]) for (rr,pp),t in ordered]
  if best is not None and d>=best[0]:break
 return None if best is None else best[2],{'expanded':expanded,'states':states,'beam':beam,'mode':mode}

def optimize_atoms(n,g,*,beam=128):
 rows,atoms=capture(n,g);m0=metrics(n,g);best=g;bm=m0;trace=[];kind='R14'
 if rows!=[1<<i for i in range(n)] or not atoms or n>7 or len(atoms)>24:return g,{'method':'retained: out of graph bounds','baseline':m0,'selected':m0,'trace':[]}
 for name,a in [('native',atoms),('parity',exact_parity_expansion(atoms))]:
  if name=='parity' and a==atoms:continue
  if len(a)>24:continue
  # Native phase costs fixed by representation, determine exact maximum
  # permissible CX from both native and entangler guard.
  native=len(a);ent=sum(1 if op=='CZ' else 6 if op=='CCZ' else 0 for op,ms in a);t=sum((c&1) if op=='P8' else 7 if op=='CCZ' else 0 for (op,ms),c in a.items());cap=min(m0['native']-native,m0['entanglers']-ent,m0['cx'])
  if cap<0 or t>m0['t']:continue
  for mode in range(2):
   q,det=route(n,a,cap,beam=beam,mode=mode)
   if q is None:trace.append({'representation':name,'mode':mode,'status':'no bounded path',**det});continue
   m=metrics(n,q);cert=verify(n,g,q);eligible=all(m[z]<=m0[z] for z in ('cx','native','entanglers','depth','t'));trace.append({'representation':name,'mode':mode,'metrics':m,'eligible':eligible,**det})
   if eligible and tuple(m[z] for z in ('entanglers','t','native','depth'))<tuple(bm[z] for z in ('entanglers','t','native','depth')):best,bm,kind=q,m,f'{name}-walk-{mode}'
 return best,{'method':kind,'baseline':m0,'selected':bm,'trace':trace,'certificate':verify(n,g,best)}
