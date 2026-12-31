"""Finite-difference/Gray walk for paired controlled inverse-norm targets.
Exact on all dirty h,r,ctrl and source/target values; no clean helper added.
"""
from bank_kernel import init,kmb_ops,HERE
from pathlib import Path
import hashlib,json,sys,collections,itertools
import numpy as np
import kickmix as km

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def install(ctx):
 stats=collections.Counter();original=ctx['affine_inverse'];F6=ctx['F6'];F3=ctx['F3']
 def new_inverse(w,cols,const,target,ctrl,helpers,dirty,clean_extra=None):
  assert len(w)==len(target)==12 and len(helpers)==9
  u=helpers[:6];v=helpers[6:];r,h=dirty
  if clean_extra is not None:r=clean_extra
  assert len(set(w+target+u+v+[ctrl,r,h]))==36
  forms=ctx['affine_forms'](cols,const,ctx['to12']);A=forms[:6];B=forms[6:];C=[(a^b,c^d)for (a,c),(b,d)in zip(A,B)]
  norm6=ctx['affine_norm'](w,A,B,u,F6,ctx['delta12'],ctx['T6']);map_u=ctx['linear'](u,ctx['to6'])
  norm3=ctx['norm'](u[:3],u[3:],v,F3,ctx['delta6'],ctx['T3']);inv3=ctx['invert3'](v);map_t=ctx['linear'](target,ctx['to12'])
  def combine_vectors(a,b):return tuple(sorted(set(a)^set(b)))
  def h_toggle(alpha):
   m,c=alpha
   if not m:return [f'CX q{ctrl} q{h}']if c else []
   pa,ga,zero=ctx['expose'](w,alpha);assert pa is not None and not zero
   return ga+[f'CCX q{ctrl} q{pa} q{h}']+ga[::-1]
  def fanout(vect,second):
   if not vect:return []
   t,*rest=vect;fan=[f'CX q{t} q{x}'for x in rest]
   return fan+[f'CCX q{r} q{second} q{t}']+fan[::-1]
  def ax(a,b):return(a[0]^b[0],a[1]^b[1])
  def acc_pair():
   g=[]
   for ma,mb,mt in ctx['T6']:
    groups={};constant=()
    for forms,dst in ((C,target[:6]),(B,target[6:])):
     alpha=ctx['combine'](forms,ma)
     if alpha==(0,0):continue
     vect=tuple(q for i,q in enumerate(dst)if mt>>i&1)
     if alpha==(0,1):constant=combine_vectors(constant,vect)
     else:groups[alpha]=combine_vectors(groups.get(alpha,()),vect)
    groups={a:v for a,v in groups.items()if v}
    if not groups and not constant:continue
    beta=[];clean=[]
    for mask,j in ctx['invnorm_masks'](mb):
     pu,gu=ctx['parity_frame'](u,mask)
     beta+=gu+[f'CCX q{pu} q{v[j]} q{r}']+gu[::-1]
     clean+=gu+[f'CZ q{pu} q{v[j]} if b{ctx["CBIT"]}']+gu[::-1]
    # all variable outputs share one initial r*h0 readout via dual fanout
    av=tuple(sorted(q for v in groups.values()for q in v))
    assert len(av)==len(set(av))
    direct=fanout(constant,ctrl)
    first=fanout(av,h);prev=(0,0)
    walk=[];reverse_walk=[]
    for alpha,vv in groups.items():
     jump=h_toggle(ax(alpha,prev));obs=fanout(vv,h)
     walk+=jump+obs
     reverse_walk=obs+jump+reverse_walk
     prev=alpha
    if clean_extra is None:
     # r0 row, switch to r0+beta at final alpha, then reverse row.
     core=direct+first+walk+beta+reverse_walk+first+direct+beta[::-1]
    else:
     # r=beta clean, one row and restore h; existing HMR phase payment unchanged.
     core=beta+direct+first+walk+h_toggle(prev)+[f'HMR q{r} b{ctx["CBIT"]}']+clean
    g+=core;stats['terms']+=1;stats['two_variable_groups']+=len(groups)==2;stats['one_variable_group']+=len(groups)==1;stats['constant_terms']+=bool(constant)
   return g
  return map_t+norm6+map_u+norm3+inv3+acc_pair()+inv3[::-1]+norm3[::-1]+map_u[::-1]+norm6[::-1]+map_t[::-1]
 ctx['affine_inverse']=new_inverse
 return original,new_inverse,stats

def make(width,heads,emit=True):
 ctx=init(width);old,new,stats=install(ctx);mapping=list(range(width));rows=[]
 source=HERE/'r1'/'binaries'/str(width);manifest=json.loads((source/'manifest.json').read_text());pins={r['file']:r for r in manifest['files']};out=HERE/'gray-output'/str(width);out.mkdir(parents=True,exist_ok=True)
 for j,i in enumerate(reversed(range(32))):
  p0,p1,n,d=ctx['layout'](i);delta=ctx['H'][ctx['nodes'][i]]
  if i in heads:
   for inverse in (False,True):
    name=f'{"inverse" if inverse else "forward"}-{j:02}.kmb';p=source/name
    assert sha(p)==pins[name]['sha256']
    ctx['affine_inverse']=old;g0=ctx['relabel'](ctx['local_step'](p0,p1,n,d,delta,inverse=inverse),mapping)
    assert g0==kmb_ops(p),(width,i,inverse)
    ctx['affine_inverse']=new;g1=ctx['relabel'](ctx['local_step'](p0,p1,n,d,delta,inverse=inverse),mapping)
    c=ctx['bc'](g1);p1out=out/name;c.to_file(str(p1out),format='kmb');c=km.Circuit.from_file(str(p1out),format='kmb');nt=int(c.operation_statistics().num_toffoli_like);base=int(pins[name]['T_like'])
    assert nt<=base and len(c)==len(g1)
    row={'width':width,'head':i,'inverse':inverse,'file':name,'baseline_T':base,'candidate_T':nt,'saved':base-nt,'baseline_ops':len(g0),'candidate_ops':len(g1),'baseline_sha256':pins[name]['sha256'],'candidate_sha256':sha(p1out)}
    rows.append(row);print(row,flush=True)
  logical=list(range(24*i))+[q for w in d for q in w]+p0+p1+[q for w in n for q in w]+list(range(852,width));mapping=[mapping[q]for q in logical]
 out_receipt={'width':width,'scope':'R1 literal native head binary regeneration and exact controlled inverse-norm Gray walk replacement, not complete decoder','rows':rows,'total_static_T_saved':sum(r['saved']for r in rows),'stats':dict(stats)}
 (out/'gate-receipt.json').write_text(json.dumps(out_receipt,indent=2)+'\n')
 return out_receipt
if __name__=='__main__':
 width=int(sys.argv[1]);heads=set(map(int,sys.argv[2:]))if len(sys.argv)>2 else set(range(32));make(width,heads)
