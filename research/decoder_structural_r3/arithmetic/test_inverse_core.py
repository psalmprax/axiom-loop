from pathlib import Path
import sys,json,numpy as np
import kickmix as km
from bank_kernel import init,HERE
from inverse_core import install
from verify_gray import mul

def power(x,e):
 a=1
 while e:
  if e&1:a=mul(a,x)
  x=mul(x,x);e>>=1
 return a

def run():
 ctx=init(889);_,inv,stats=install(ctx)
 w=list(range(12));target=list(range(12,24));helpers=list(range(24,33));dirty=list(range(33,42));ctrl=42;clean=43;N=4096
 xs=np.arange(N,dtype=np.uint16);rng=np.random.default_rng(774411)
 def bits(x,n):return ((x[None,:]>>np.arange(n,dtype=np.uint16)[:,None])&1).astype(bool)
 rows=[]
 charts=[('identity',[1<<i for i in range(12)],0),('Frobenius-plus-identity',[mul(1<<i,1<<i)^(1<<i)for i in range(12)],2048)]
 for name,cols,c in charts:
  vals=[c^int(__import__('functools').reduce(int.__xor__,(v for j,v in enumerate(cols)if int(x)>>j&1),0))for x in xs];ys=np.array([power(v,4094)if v else 0 for v in vals],dtype=np.uint16)
  for mode,ct,ce in [('unconditional',None,None),('clean-unconditional',None,clean),('dirty-conditional',ctrl,None),('clean-conditional',ctrl,clean)]:
   d=[]if ct is None and ce is not None else dirty[:6]if ct is None else dirty
   g=inv(w,cols,c,target,ct,helpers,d,ce);width=max(w+target+helpers+d+([ct]if ct is not None else [])+([ce]if ce is not None else []))+1
   C=km.Circuit('\n'.join([f'APPEND_TO_REGISTER q{i} r0'for i in range(width)]+['REGISTER r0']+g));p=HERE/f'inverse-core-{name}-{mode}.kmb';C.to_file(str(p),format='kmb');C=km.Circuit.from_file(str(p),format='kmb');q=km.array([km.q(i)for i in range(width)])
   for seed in (29117,29119):
    s=rng.integers(0,2,(width,N),dtype=np.uint8).astype(bool);s[w]=bits(xs,12);s[helpers]=False
    if ce is not None:s[ce]=False
    e=s.copy();e[target]^=bits(ys,12)if ct is None else bits(ys,12)&s[ct][None,:]
    z=km.Simulator(batch_size=N,seed=seed,counting_operations=True);z.use_same_registers_as(C);z.write_across_shots(q,s);z.do(C);a=z.read_across_shots(q);p0=z.read_phase_flipped_across_shots();errs=int((a^e).any(axis=0).sum());phase=int(p0.sum());assert not(errs or phase),(name,mode,seed,errs,phase)
    row={'chart':name,'mode':mode,'seed':seed,'lanes':N,'T':int(C.operation_statistics().num_toffoli_like),'value_errors':errs,'phase_errors':phase,'width':width};rows.append(row);print(row,flush=True)
 receipt={'passed':True,'scope':'complete native inverse-XOR primitive, all 4096 source values across two affine charts and two seeds; arbitrary dirty target/borrow, helper restore and phase; not complete decoder','rows':rows,'total_lanes':sum(r['lanes']for r in rows),'stats':dict(stats)};(HERE/'inverse-core-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
if __name__=='__main__':run()
