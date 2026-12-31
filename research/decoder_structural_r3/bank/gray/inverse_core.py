"""Exact whole-word inverse-XOR with controlled-beta dirty-field transport.
Inputs: w12, affine scalar columns/constant, arbitrary target12, ctrl optionally None,
9 clean helpers, >=6 arbitrary dirty borrowed wires (>=9 if conditional without E).
Optional clean_extra E supplies one clean selector-product qubit. All operands disjoint.
All helper/borrowed/input states restored; target XORs ctrl*(affine(w))^-1, with 0^-1=0.
"""
from collections import Counter

def install(ctx):
 stats=Counter();original=ctx['affine_inverse'];F6=ctx['F6'];F3=ctx['F3']
 def inv(w,cols,const,target,ctrl,helpers,dirty,clean_extra=None):
  assert len(w)==len(target)==12 and len(helpers)==9 and (len(dirty)>=6 or (ctrl is None and clean_extra is not None))
  u=helpers[:6];v=helpers[6:];R=dirty[:6];H=dirty[6:9]
  conditional=ctrl is not None
  if conditional and clean_extra is None:assert len(H)==3
  allw=w+target+u+v+R+H+([ctrl]if conditional else [])+([clean_extra]if clean_extra is not None else [])
  assert len(set(allw))==len(allw)
  forms=ctx['affine_forms'](cols,const,ctx['to12']);A=forms[:6];B=forms[6:];C=[(a^b,c^d)for (a,c),(b,d)in zip(A,B)]
  # Existing R1 exact norm and inverse3; unchanged.
  norm6=ctx['affine_norm'](w,A,B,u,F6,ctx['delta12'],ctx['T6']);map_u=ctx['linear'](u,ctx['to6']);norm3=ctx['norm'](u[:3],u[3:],v,F3,ctx['delta6'],ctx['T3']);inv3=ctx['invert3'](v);map_t=ctx['linear'](target,ctx['to12'])
  map_R=ctx['linear'](R,ctx['to6']) if R else [];conj=[f'CX q{b} q{a}'for a,b in zip(u[:3],u[3:])]
  def beta(scalar):
   # XOR inverse norm word assembled from arbitrary input scalar3 into dirty R6.
   return map_R+conj+ctx['prod_small'](u[:3],scalar,R[:3],ctx['T3'])+conj+ctx['prod_small'](u[3:],scalar,R[3:],ctx['T3'])+map_R[::-1]
  def readout():
   gates=[]
   for forms,dst in ((C,target[:6]),(B,target[6:])):
    for ma,mb,mt in ctx['T6']:
     p,ga,c=ctx['expose'](w,ctx['combine'](forms,ma))
     if p is None and not c:continue
     pb,gb=ctx['parity_frame'](R,mb);dest=[q for i,q in enumerate(dst)if mt>>i&1];t,*ts=dest;fan=[f'CX q{t} q{x}'for x in ts]
     root=f'CCX q{p} q{pb} q{t}'if p is not None else f'CX q{pb} q{t}'
     gates+=ga+gb+fan+[root]+fan[::-1]+gb[::-1]+ga[::-1]
   return gates
  M=[] if not conditional and clean_extra is not None else readout()
  if not conditional and clean_extra is not None:
   E=clean_extra;cb=ctx['CBIT'];core=[]
   # Unconditional dual output: one clean projected beta bit shared over
   # both GF64 product outputs. Each projection has at most three GF8 terms.
   for ma,mb,mt in ctx['T6']:
    roots=[]
    for forms,dst in ((C,target[:6]),(B,target[6:])):
     p,ga,c=ctx['expose'](w,ctx['combine'](forms,ma))
     if p is None and not c:continue
     dest=[q for i,q in enumerate(dst)if mt>>i&1];t,*ts=dest;fan=[f'CX q{t} q{x}'for x in ts]
     root=f'CCX q{p} q{E} q{t}'if p is not None else f'CX q{E} q{t}'
     roots+=ga+fan+[root]+fan[::-1]+ga[::-1]
    if not roots:continue
    V=[];cleanup=[]
    for mask,j in ctx['invnorm_masks'](mb):
     pp,gg=ctx['parity_frame'](u,mask)
     V+=gg+[f'CCX q{pp} q{v[j]} q{E}']+gg[::-1]
     cleanup+=gg+[f'CZ q{pp} q{v[j]} if b{cb}']+gg[::-1]
    core+=V+roots+[f'HMR q{E} b{cb}']+cleanup
   stats['clean_unconditional_cores']+=1
  elif not conditional:
   V=beta(v);core=V+M+V[::-1]+M
   stats['unconditional_cores']+=1
  elif clean_extra is None:
   # H toggles by ctrl*inverse-norm3; transport dirty-field finite difference.
   V=beta(H);toggle=[f'CCX q{ctrl} q{a} q{b}'for a,b in zip(v,H)]
   core=M+V+toggle+V+M+V[::-1]+toggle[::-1]+V[::-1]
   stats['dirty_conditional_cores']+=1
  else:
   E=clean_extra;cb=ctx['CBIT'];V=list(map_R)
   # Compute one clean ctrl*v_j, then six rank-one actions by the fixed
   # small-field scalar, then HMR exact CZ. Repeat for j=0,1,2.
   for j in range(3):
    V += [f'CCX q{ctrl} q{v[j]} q{E}']+conj
    for z in range(6):
     c=F3.mul(1<<(z%3),1<<j);offset=0 if z<3 else 3
     dest=[R[offset+k]for k in range(3)if c>>k&1];t,*ts=dest;fan=[f'CX q{t} q{x}'for x in ts]
     V+=fan+[f'CCX q{E} q{u[z]} q{t}']+fan[::-1]
    V+=conj+[f'HMR q{E} b{cb}',f'CZ q{ctrl} q{v[j]} if b{cb}']
   V+=map_R[::-1]
   core=V+M+V+M
   stats['clean_conditional_cores']+=1
  stats['core_T']+=sum(x.startswith('CCX ')for x in core)
  return map_t+norm6+map_u+norm3+inv3+core+inv3[::-1]+norm3[::-1]+map_u[::-1]+norm6[::-1]+map_t[::-1]
 ctx['affine_inverse']=inv
 return original,inv,stats
