"""Reciprocal GF4096 chart, including trace-dual mask transport.
All transformed inputs legal. No labels used to choose a chart."""
from pathlib import Path
import numpy as np,sys,json,hashlib,time,argparse
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'assets/contest/kickmix'),str(ROOT/'assets/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
from reciprocal_math import M,Q,A,L,PAR,cols,vmul,transport
def native(c,s,b,y,seed):
 spec=off.ProblemSpecDQI.benchmark_instance();q,m,a=off.validate_registers(c,spec)
 q,m,a=km.array(q),km.array(m),km.array(a)
 sim=km.Simulator(batch_size=len(y),debug_print=False,counting_operations=True,seed=seed);sim.use_same_registers_as(c)
 qi=off.to_bits(s,12);bi=off.to_bits(b,12)
 sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.perf_counter();sim.do(c)
 v=(sim.read_across_shots(q)^qi).any(axis=0)|sim.read_across_shots(a).any(axis=0)
 raw=sim.read_phase_flipped_across_shots()^y;mm=(sim.read_across_shots(m)^bi).any(axis=0)
 return {'value':np.flatnonzero(v).tolist(),'phase':np.flatnonzero(raw&~v).tolist(),'raw_phase':np.flatnonzero(raw).tolist(),'mask':np.flatnonzero(mm).tolist(),'union':np.flatnonzero(v|raw).tolist(),'T':int(sim.operation_statistics().num_toffoli_like),'seconds':time.perf_counter()-t}
def fresh(seed,n):
 rng=np.random.default_rng(seed);s=np.empty((n,70),int);b=rng.integers(0,Q,(n,M));y=np.zeros(n,bool)
 for i in range(n):
  w=i%36; js=rng.choice(M,w,replace=False);e=rng.integers(1,Q,w);s[i]=np.bitwise_xor.reduce(vmul(e[None,:],A[np.arange(1,71)[:,None]*js[None,:]%M]),axis=1,initial=0)
  y[i]=bool(np.bitwise_xor.reduce(PAR[b[i,js]&e],initial=0))
  ss,bb=transport(s[i:i+1],b[i:i+1]);e1=vmul(e,A[71*js%M]);j1=(-js)%M
  s1=np.bitwise_xor.reduce(vmul(e1[None,:],A[np.arange(1,71)[:,None]*j1[None,:]%M]),axis=1,initial=0)
  assert np.array_equal(s1,ss[0]) and bool(np.bitwise_xor.reduce(PAR[bb[0,j1]&e1],initial=0))==y[i]
 return s,b,y
def main():
 ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('out',type=Path);args=ap.parse_args()
 assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
 c=km.Circuit.from_file(str(args.source),format='kmb')
 rows=[]
 for label,panel in [('frozen',ROOT/'assets/narrow-delivery/chart/frozen.npz'),('independent',ROOT/'assets/narrow-delivery/peer/independent-stress-panel.npz'),('fresh',None)]:
  if panel:
   z=np.load(panel);s,b,y=[z[k]for k in ('syndrome','mask','phase')]
  else:s,b,y=fresh(20261231145571,720)
  ss,bb=transport(s,b);s2,b2=transport(ss,bb);assert np.array_equal(s,s2)and np.array_equal(b,b2)
  for seed in [548920,873198]:
   r=native(c,s,b,y,seed);rr=native(c,ss,bb,y,seed);over=len(set(r['union'])&set(rr['union']))
   row={'label':label,'seed':seed,'shots':len(y),'identity':r,'inverse':rr,'both_fail':over,'identity_only':len(set(r['union'])-set(rr['union'])),'inverse_only':len(set(rr['union'])-set(r['union']))};rows.append(row)
   print(label,seed,len(r['union']),len(rr['union']),over, 'phase', len(r['phase']),len(rr['phase']),flush=True)
   args.out.write_text(json.dumps({'source_sha':sha(args.source),'width':c.num_qubits,'rows':rows,'scope':'host-conjugated exact reciprocal chart, not compiled candidate, no adaptive selector'},indent=2))
if __name__=='__main__':main()
