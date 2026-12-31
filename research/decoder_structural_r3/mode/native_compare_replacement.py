"""Original verifier callbacks, matched and fresh seeds; no sample selection."""
import argparse,hashlib,time,json,multiprocessing as mp
from pathlib import Path
import numpy as np
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'assets/contest/kickmix'),str(ROOT/'assets/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(a):return hashlib.sha256(np.packbits(np.asarray(a).reshape(-1)).tobytes()).hexdigest()
TASK_FN=None
def run_task(i):return TASK_FN(i)
def main():
 global TASK_FN
 p=argparse.ArgumentParser();p.add_argument('--shots',type=int,default=4096);p.add_argument('--batch',type=int,default=2048);p.add_argument('--seed',type=int,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=1);p.add_argument('--only-batch',type=int,action='append');p.add_argument('--candidate',type=Path,default=ROOT/'root/adaptive.kmb');p.add_argument('--build',type=Path,default=ROOT/'root/build.json');args=p.parse_args()
 assert args.shots%args.batch==0
 assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
 assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
 build=json.loads(args.build.read_text())
 paths=[ROOT/'narrow-architecture/full_mode_combined.kmb',args.candidate];assert [sha(x)for x in paths]==['010a184350fb6b594d86cc6e102afa6f33c919b5fc3f209f3bb2bfe6053c3304',build['candidate_sha256']];build['comparison_source_sha256']=sha(paths[0])
 circuits=[km.Circuit.from_file(str(f),format='kmb')for f in paths]
 print('loaded',[(c.num_qubits,c.num_bits,len(c),c.operation_statistics().num_toffoli_like)for c in circuits],flush=True)
 assert all(c.num_qubits==889 and c.operation_statistics().num_toffoli_like==334686 for c in circuits)
 spec=off.ProblemSpecDQI.benchmark_instance(num_shots=args.shots);pr=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
 tables=off.FieldTables(km.GF2Field(spec.degree));regs=[off.validate_registers(c,spec)for c in circuits]
 seq=np.random.SeedSequence(args.seed,pool_size=8).generate_state(8*(args.shots//args.batch),dtype=np.uint64).reshape(-1,2,4)
 rows=[]
 def run(c,reg,qi,bi,y,seed):
  q,m,a=reg;q=km.array(q);m=km.array(m);a=km.array(a)
  sim=km.Simulator(batch_size=args.batch,debug_print=False,counting_operations=True,seed=seed);sim.use_same_registers_as(c)
  sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.perf_counter();sim.do(c);elapsed=time.perf_counter()-t
  qo=sim.read_across_shots(q);ao=sim.read_across_shots(a);mo=sim.read_across_shots(m);phase=sim.read_phase_flipped_across_shots()
  v=(qo^qi).any(axis=0)|ao.any(axis=0);raw=phase^y;mm=(mo^bi).any(axis=0);stats=sim.operation_statistics()
  return {'value_errors':int(v.sum()),'exclusive_phase_errors':int((raw&~v).sum()),'raw_phase_errors':int(raw.sum()),'mask_errors':int(mm.sum()),'ancilla_errors':int(ao.any(axis=0).sum()),'T':int(stats.num_toffoli_like),'instructions':int(stats.num_instructions),'seconds':elapsed,'value_indices':np.flatnonzero(v).tolist(),'phase_indices':np.flatnonzero(raw).tolist(),'mask_indices':np.flatnonzero(mm).tolist(),'phase_digest':digest(phase),'value_digest':digest(qo),'ancilla_digest':digest(ao),'mask_digest':digest(mo)}
 def save():
  n=sum(x['shots']for x in rows);arms=[]
  for tag in ('source','candidate'):
   k=sum(x[tag]['value_errors']+x[tag]['exclusive_phase_errors']for x in rows);T=sum(x[tag]['T']for x in rows);eps=off.clopper_pearson_upper_bound(k,n,log2_delta=off.DEFAULT_LOG2_DELTA)
   arms.append({'tag':tag,'errors':k,'mask_errors':sum(x[tag]['mask_errors']for x in rows),'active_T_sum':T,'mean_T':T/n,'effective_error':float(eps),'score':float(off.repetition_overhead(eps)*889**2*T/n) if eps<1/16 else None,'instructions':sum(x[tag]['instructions']for x in rows),'seconds':sum(x[tag]['seconds']for x in rows)})
  result={'scope':'native original verifier sampler/core, identical seed pair; not official full CLI or leaderboard; reaction depth separately measured','source_sha256':build['comparison_source_sha256'],'candidate_sha256':build['candidate_sha256'],'shots_each':n,'requested_shots':args.shots,'seed_sequence':args.seed,'arms':arms,'matched':all(x['source']['value_indices']==x['candidate']['value_indices'] and x['source']['phase_indices']==x['candidate']['phase_indices']for x in rows),'rows':rows}
  args.out.write_text(json.dumps(result,indent=2));return result
 def task(i):
  rg,rs=[int.from_bytes(x,'little')for x in seq[i]];s,b,y=off.sample_shots(spec,tables,np.random.default_rng(rg),args.batch,pr);qi=off.to_bits(s,12);bi=off.to_bits(b,12)
  values={}
  for k in ([0,1]if i%2==0 else [1,0]):values[k]=run(circuits[k],regs[k],qi,bi,y,rs)
  return {'batch':i,'shots':args.batch,'rng':rg,'simseed':rs,'input_digest':digest(qi),'mask_input_digest':digest(bi),'source':values[0],'candidate':values[1]}
 def accept(row):
  rows.append(row);rows.sort(key=lambda x:x['batch']);r=save();a,b=row['source'],row['candidate'];print(row['batch'],'shots',r['shots_each'],'delta T',a['T']-b['T'],'errors',[v['value_errors']+v['exclusive_phase_errors']for v in (a,b)],'mask',[v['mask_errors']for v in (a,b)],'seconds',[round(v['seconds'],2)for v in (a,b)],flush=True)
  return r
 TASK_FN=task
 indices=list(range(len(seq))) if args.only_batch is None else args.only_batch
 assert all(0<=i<len(seq)for i in indices)
 if args.workers>1:
  with mp.get_context('fork').Pool(args.workers) as pool:
   for row in pool.imap_unordered(run_task,indices,chunksize=1):r=accept(row)
 else:
  for i in indices:r=accept(task(i))
 if r['arms'][1]['mask_errors'] or r['arms'][1]['errors']>r['arms'][0]['errors']:
  print('candidate refusal on panel',flush=True);return 2
 print(json.dumps(r['arms'],indent=2),flush=True);return 0
if __name__=='__main__':raise SystemExit(main())
