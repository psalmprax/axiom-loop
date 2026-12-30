"""Full signed native bridge covariance, including failed observed outputs.
Compare emitted conjugate on original input vs original decoder on explicitly
Frobenius-transformed syndrome/mask input. All syndrome, mask, phase and junk
bits checked, same random HMR seeds; no postselection or host correction.
"""
from pathlib import Path
import argparse,json,hashlib,gc,time,sys
import numpy as np
R=Path(__file__).parent;BASE=R.parents[1];INPUT=BASE/'shtuka-r8/decoder-input';sys.path[:0]=[str(INPUT/'contest/kickmix'),str(INPUT/'contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
from build_frob import matrices,apply,sha

def unpack(x):return np.sum(x.reshape(-1,12,x.shape[1]).astype(np.int64)*(1<<np.arange(12)[None,:,None]),axis=1).T

def digest(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()

def native(path,S,B,seed):
 c=km.Circuit.from_file(str(path),format='kmb');spec=off.ProblemSpecDQI.benchmark_instance(num_shots=len(S));q,b,a=off.validate_registers(c,spec);q,b=km.array(q),km.array(b);n=len(S);sim=km.Simulator(batch_size=n,debug_print=False,counting_operations=True,seed=seed);sim.use_same_registers_as(c)
 sim.write_across_shots(q,off.to_bits(S,12));sim.write_across_shots(b,off.to_bits(B,12));t=time.perf_counter();sim.do(c);used=time.perf_counter()-t
 Q=sim.read_across_shots(q);B=sim.read_across_shots(b);A=sim.read_across_shots(a);P=sim.read_phase_flipped_across_shots();stats=sim.operation_statistics();T=int(stats.num_toffoli_like);ops=dict(stats)
 del sim,c;gc.collect();return unpack(Q),unpack(B),A,P,T,ops,used

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('candidate',type=Path);p.add_argument('panel',type=Path);p.add_argument('meta',type=Path);p.add_argument('out',type=Path);p.add_argument('--power',type=int,default=1);a=p.parse_args();z=np.load(a.panel);S=z['syndrome'];B=z['mask'];P=z['phase'];meta=json.loads(a.meta.read_text());entries=meta['meta'];assert len(entries)==len(S)
 f,fi,du,dui,m,mi,dest=matrices(a.power);dest=np.array(dest,np.int64);F,Fi,D,Di=[np.array([apply(x,v)for v in range(4096)],np.int64)for x in (f,fi,du,dui)]
 Sf=F[S];Bf=np.empty_like(B);Bf[:,dest]=D[B];assert np.array_equal(Fi[Sf],S)and np.array_equal(Di[Bf[:,dest]],B)
 res=[]
 for seed in (14010701,14010703):
  x=native(a.source,Sf,Bf,seed);y=native(a.candidate,S,B,seed)
  expected=(Fi[x[0]],Di[x[1][:,dest]],x[2],x[3]);qdiff=y[0]^expected[0];bdiff=y[1]^expected[1];adiff=y[2]^expected[2];pdiff=y[3]^expected[3]
  assert not(qdiff.any()or bdiff.any()or adiff.any()or pdiff.any());assert x[4]==y[4]
  val=(y[0]!=S).any(axis=1)|y[2].any(axis=0);raw=y[3]^P;mask=(y[1]!=B).any(axis=1);union=val|raw|mask
  sourceval=(x[0]!=Sf).any(axis=1)|x[2].any(axis=0);sourceraw=x[3]^P;sourcemask=(x[1]!=Bf).any(axis=1);assert np.array_equal(val,sourceval)and np.array_equal(raw,sourceraw)and np.array_equal(mask,sourcemask)
  r={'seed':seed,'shots':len(S),'all_syndrome_output_bits':int(S.size*12),'all_mask_output_bits':int(B.size*12),'all_ancilla_output_bits':int(y[2].size),'all_phase_outputs':int(P.size),'transformed_actual_syndrome_matches':int(S.size*12),'transformed_actual_mask_matches':int(B.size*12),'transformed_actual_ancilla_matches':int(y[2].size),'transformed_actual_phase_matches':int(P.size),'candidate_value_errors':int(val.sum()),'candidate_raw_phase_errors':int(raw.sum()),'candidate_exclusive_phase_errors':int((raw&~val).sum()),'candidate_mask_errors':int(mask.sum()),'candidate_union_errors':int(union.sum()),'candidate_value_indices':np.flatnonzero(val).tolist(),'candidate_raw_phase_indices':np.flatnonzero(raw).tolist(),'candidate_union_indices':np.flatnonzero(union).tolist(),'source_transformed_active_T':x[4],'candidate_active_T':y[4],'source_transformed_seconds':x[6],'candidate_seconds':y[6],'source_transformed_ops':x[5],'candidate_ops':y[5]}
  print({k:v for k,v in r.items()if k not in ('candidate_value_indices','candidate_raw_phase_indices','candidate_union_indices','source_transformed_ops','candidate_ops')},flush=True);res.append(r)
 data={'source_sha256':sha(a.source),'candidate_sha256':sha(a.candidate),'panel_sha256':sha(a.panel),'power':a.power,'scope':'complete native covariance only, signed full output including errors; phases evaluated on original planted masks; no performance promotion','runs':res};a.out.write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
