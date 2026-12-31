"""Word-level dirty bilinear finite-difference Gray walk (12 existing borrowed dirty bits)."""
from bank_kernel import init,kmb_ops,HERE,section
import sys,hashlib,json,collections
import kickmix as km

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

from inverse_core import install as install_core
def install(ctx):
 orig,new,stats=install_core(ctx);oldstep=ctx['local_step']
 exec(section('def local_step(p0,p1,n,d,c,inverse=False):','rows=[]\nfor i in (0,15,31):').replace('n[0][:2]','n[0]'),ctx)
 return orig,new,oldstep,ctx['local_step'],stats

def make(width,heads):
 ctx=init(width);old,new,oldstep,newstep,stats=install(ctx);mapping=list(range(width));rows=[]
 source=HERE/'r1'/'binaries'/str(width);manifest=json.loads((source/'manifest.json').read_text());pins={r['file']:r for r in manifest['files']};out=HERE/'core-output'/str(width);out.mkdir(parents=True,exist_ok=True)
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
 report={'width':width,'scope':'R1 literal native head binary regeneration and exact controlled-beta word inverse with dirty n0 borrow; not complete decoder','rows':rows,'total_static_T_saved':sum(r['saved']for r in rows),'stats':dict(stats)}
 (out/'gate-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
 return report
if __name__=='__main__':make(int(sys.argv[1]),set(map(int,sys.argv[2:]))if len(sys.argv)>2 else set(range(32)))
