"""Word-level dirty bilinear finite-difference Gray walk (12 existing borrowed dirty bits)."""
from bank_kernel import init,kmb_ops,HERE,section
import sys,hashlib,json,collections
import kickmix as km

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def install(ctx):
 stats=collections.Counter();original=ctx['affine_inverse'];F6=ctx['F6'];F3=ctx['F3']
 def inverse_word(w,cols,const,target,ctrl,helpers,dirty,clean_extra=None):
  assert len(dirty)==12
  u=helpers[:6];v=helpers[6:];R=dirty[:6];H=dirty[6:]
  assert len(set(w+target+u+v+R+H+[ctrl]))==46
  forms=ctx['affine_forms'](cols,const,ctx['to12']);A=forms[:6];B=forms[6:];C=[(a^b,c^d)for (a,c),(b,d)in zip(A,B)]
  norm6=ctx['affine_norm'](w,A,B,u,F6,ctx['delta12'],ctx['T6']);map_u=ctx['linear'](u,ctx['to6']);norm3=ctx['norm'](u[:3],u[3:],v,F3,ctx['delta6'],ctx['T3']);inv3=ctx['invert3'](v);map_t=ctx['linear'](target,ctx['to12'])
  # H ^= ctrl*affine(w). Derive rank-one output-direction × input-parity decomposition.
  def h_update(forms):
   cs=[sum(((a>>j)&1)<<i for i,(a,c)in enumerate(forms))for j in range(12)]
   bias=sum(c<<i for i,(a,c)in enumerate(forms));basis={};directions=[];coeff=[]
   def red(x,m=0):
    for k,(y,z)in sorted(basis.items(),reverse=True):
     if x>>k&1:x^=y;m^=z
    return x,m
   for c in cs:
    r,m=red(c)
    if r:
     idx=len(directions);directions.append(c);basis[r.bit_length()-1]=(r,m^(1<<idx))
   for c in cs:
    r,m=red(c);assert not r;coeff.append(m)
   gates=[]
   for i,col in enumerate(directions):
    mask=sum(((a>>i)&1)<<j for j,a in enumerate(coeff));assert mask
    pp,gg=ctx['parity_frame'](w,mask);targets=[q for j,q in enumerate(H)if col>>j&1];t,*ts=targets;fan=[f'CX q{t} q{x}'for x in ts]
    gates+=gg+fan+[f'CCX q{ctrl} q{pp} q{t}']+fan[::-1]+gg[::-1]
   gates += [f'CX q{ctrl} q{q}'for j,q in enumerate(H)if bias>>j&1]
   stats['conditional_affine_rank']+=len(directions)
   return gates
  # Two GF8 products materialize beta XOR in arbitrary-dirty R6;
  # input and borrowed R word are mapped by exact linear conjugations.
  map_R=ctx['linear'](R,ctx['to6']);conj=[f'CX q{b} q{a}'for a,b in zip(u[:3],u[3:])]
  beta=map_R+conj+ctx['prod_small'](u[:3],v,R[:3],ctx['T3'])+conj+ctx['prod_small'](u[3:],v,R[3:],ctx['T3'])+map_R[::-1]
  # Product into one or both dirty target halves, shared rank-15 term and dual fanout.
  def readout(halves):
   g=[]
   for ma,mb,mt in ctx['T6']:
    pa,ga=ctx['parity_frame'](H,ma);pb,gb=ctx['parity_frame'](R,mb)
    dest=[target[6*half+j]for half in halves for j in range(6)if mt>>j&1];t,*ts=dest;fan=[f'CX q{t} q{x}'for x in ts]
    g+=ga+gb+fan+[f'CCX q{pa} q{pb} q{t}']+fan[::-1]+gb[::-1]+ga[::-1]
   return g
  hc=h_update(C);ha=h_update(A);both=readout((0,1));left=readout((0,));right=readout((1,))
  core=both+hc+left+ha+right+beta+right+ha[::-1]+left+hc[::-1]+both+beta[::-1]
  # All operations in the replacement core are positive permutations, no HMR;
  # old source norm and inverse norm construction / cleanup are identical.
  stats['word_cores']+=1;stats['word_core_T']+=sum(g.startswith('CCX ')for g in core)
  return map_t+norm6+map_u+norm3+inv3+core+inv3[::-1]+norm3[::-1]+map_u[::-1]+norm6[::-1]+map_t[::-1]
 ctx['affine_inverse']=inverse_word
 oldstep=ctx['local_step']
 exec(section('def local_step(p0,p1,n,d,c,inverse=False):','rows=[]\nfor i in (0,15,31):').replace('n[0][:2]','n[0]'),ctx)
 return original,inverse_word,oldstep,ctx['local_step'],stats

def make(width,heads):
 ctx=init(width);old,new,oldstep,newstep,stats=install(ctx);mapping=list(range(width));rows=[]
 source=HERE/'r1'/'binaries'/str(width);manifest=json.loads((source/'manifest.json').read_text());pins={r['file']:r for r in manifest['files']};out=HERE/'word-output'/str(width);out.mkdir(parents=True,exist_ok=True)
 for j,i in enumerate(reversed(range(32))):
  p0,p1,n,d=ctx['layout'](i);delta=ctx['H'][ctx['nodes'][i]]
  if i in heads:
   for inverse in (False,True):
    name=f'{"inverse" if inverse else "forward"}-{j:02}.kmb';p=source/name;assert sha(p)==pins[name]['sha256']
    ctx['affine_inverse']=old;g0=ctx['relabel'](oldstep(p0,p1,n,d,delta,inverse=inverse),mapping);assert g0==kmb_ops(p),(width,i,inverse)
    ctx['affine_inverse']=new;g1=ctx['relabel'](newstep(p0,p1,n,d,delta,inverse=inverse),mapping)
    c=ctx['bc'](g1);p1out=out/name;c.to_file(str(p1out),format='kmb');c=km.Circuit.from_file(str(p1out),format='kmb');nt=int(c.operation_statistics().num_toffoli_like);base=int(pins[name]['T_like'])
    row={'width':width,'head':i,'inverse':inverse,'file':name,'baseline_T':base,'candidate_T':nt,'saved':base-nt,'baseline_ops':len(g0),'candidate_ops':len(g1),'baseline_sha256':pins[name]['sha256'],'candidate_sha256':sha(p1out)}
    rows.append(row);print(row,flush=True)
  logical=list(range(24*i))+[q for w in d for q in w]+p0+p1+[q for w in n for q in w]+list(range(852,width));mapping=[mapping[q]for q in logical]
 report={'width':width,'scope':'R1 literal native head binary regeneration and exact controlled inverse-norm word Gray walk with dirty 12-bit n0 borrow; not complete decoder','rows':rows,'total_static_T_saved':sum(r['saved']for r in rows),'stats':dict(stats)}
 (out/'gate-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
 return report
if __name__=='__main__':make(int(sys.argv[1]),set(map(int,sys.argv[2:]))if len(sys.argv)>2 else set(range(32)))
