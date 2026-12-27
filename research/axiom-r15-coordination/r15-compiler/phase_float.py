"""Dependency-closed affine floating across actual phase barriers.
A CX does not change phases that read only unaffected wires, even if they
read the control wire. Move only through a proven semantic commutation;
remaining dependency closure forces predecessors before phase. Combine
adjacent paid affine maps and exact involution cancellation.
"""
from joint_chart import capture,metrics,verify,affine_blocks,materialize_swaps
from phase_bank import optimize_selective

def access(g):
 op,*v=g
 if op=='CX':return {v[0]},{v[1]}
 if op=='SWAP':return set(v),set(v)
 if op=='P8':return {v[0]},set()
 if op in ('CZ','CCZ'):return set(v),set()
 raise ValueError(op)

def commute(a,b):
 ra,wa=access(a);rb,wb=access(b)
 if a[0]=='SWAP' or b[0]=='SWAP':return not ((ra|wa)&(rb|wb))
 return not (wa&rb or wb&ra)

def float_right(g):
 out=[];pending=[];moved=0
 for q0 in g:
  q=tuple(q0)
  if q[0] in ('CX','SWAP'):pending.append(q);continue
  must=[];keep=[]
  for p in reversed(pending):
   if not commute(p,q) or any(not commute(p,k) for k in must):must.append(p)
   else:keep.append(p)
  out+=must[::-1];out.append(q);pending=keep[::-1];moved+=len(keep)
 out+=pending
 return out,moved

def cancel(g):
 # Commuting involution cancellation across both phases and other affine
 # gates. Never cross an obstructing dependency. P8 coefficients are merged
 # only when same wire and commute past intervening gates.
 out=[];count=0
 for q in g:
  j=len(out)-1
  while j>=0:
   p=out[j]
   if p==q and q[0] in ('CX','SWAP','CZ','CCZ'):
    del out[j];count+=1;break
   if p[0]==q[0]=='P8' and p[1]==q[1]:
    del out[j];v=(p[2]+q[2])%8
    if v:out.append(('P8',q[1],v))
    count+=1;break
   if not commute(p,q):out.append(q);break
   j-=1
  else:out.append(q)
 return out,count

def optimize_float(n,g,oversample=True):
 g=[tuple(q) for q in g];m0=metrics(n,g);best=g;bm=m0;trace=[];kind='R14'
 def admit(name,c,moved=0,canceled=0):
  nonlocal best,bm,kind
  c=materialize_swaps(c);m=metrics(n,c);verify(n,g,c);eligible=all(m[z]<=m0[z] for z in ('cx','native','entanglers','depth','t'));trace.append({'method':name,'metrics':m,'moved_gate_phase_pairs':moved,'canceled_pairs':canceled,'eligible':eligible})
  if eligible and tuple(m[z] for z in ('entanglers','t','native','depth'))<tuple(bm[z] for z in ('entanglers','t','native','depth')):best,bm,kind=c,m,name
 a,cnt=cancel(g);admit('commuting-cancel',a,canceled=cnt)
 for direction in ('right','left'):
  a,moved=float_right(g if direction=='right' else g[::-1]);a=a if direction=='right' else a[::-1];a,cnt=cancel(a);admit(direction+'-float-cancel',a,moved,cnt)
  if len(g)>=20:
   a,_=affine_blocks(n,a);a,cnt2=cancel(a);admit(direction+'-float-block-cancel',a,moved,cnt+cnt2)
 return best,{'method':kind,'baseline':m0,'selected':bm,'trace':trace,'certificate':verify(n,g,best)}
