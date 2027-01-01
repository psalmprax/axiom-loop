"""Paired signed stress replay, retains known incumbent errors, not official score."""
from pathlib import Path
import numpy as np,sys,json,hashlib,time,argparse
from native_compare import km,off,sha,digest,ROOT
def main():
 p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
 spec=off.ProblemSpecDQI.benchmark_instance()
 paths=[ROOT/'assets/r39plus.kmb',args.candidate];circuits=[km.Circuit.from_file(str(f),format='kmb')for f in paths]
 regs=[off.validate_registers(c,spec)for c in circuits];rows=[]
 panels=[('frozen',ROOT/'assets/narrow-delivery/chart/frozen.npz'),('independent',ROOT/'assets/narrow-delivery/peer/independent-stress-panel.npz')]
 for label,filename in panels:
  data=np.load(filename);qi=off.to_bits(data['syndrome'],12);bi=off.to_bits(data['mask'],12);y=data['phase'];N=len(y)
  for seed in (202612311427,202612311429):
   results=[]
   for c,r in zip(circuits,regs):
    q,b,a=map(km.array,r)
    sim=km.Simulator(batch_size=N,debug_print=False,counting_operations=True,seed=seed);sim.use_same_registers_as(c)
    sim.write_across_shots(q,qi);sim.write_across_shots(b,bi);t=time.perf_counter();sim.do(c)
    v=(sim.read_across_shots(q)^qi).any(axis=0)|sim.read_across_shots(a).any(axis=0);raw=sim.read_phase_flipped_across_shots()^y;mm=(sim.read_across_shots(b)^bi).any(axis=0)
    results.append({'value_errors':int(v.sum()),'phase_exclusive_errors':int((raw&~v).sum()),'union':int((v|raw).sum()),'mask_errors':int(mm.sum()),'value_indices':np.flatnonzero(v).tolist(),'exclusive_phase_indices':np.flatnonzero(raw&~v).tolist(),'raw_phase_indices':np.flatnonzero(raw).tolist(),'union_indices':np.flatnonzero(v|raw).tolist(),'T':int(sim.operation_statistics().num_toffoli_like),'seconds':time.perf_counter()-t})
   left,right=results
   row={'panel':label,'seed':seed,'shots_each':N,'source':left,'candidate':right,'new_failures':sorted(set(right['union_indices'])-set(left['union_indices'])),'repaired_failures':sorted(set(left['union_indices'])-set(right['union_indices']))}
   rows.append(row);print(label,seed,[(r['value_errors'],r['phase_exclusive_errors'],r['union'],r['mask_errors'])for r in results],len(row['new_failures']),len(row['repaired_failures']),flush=True)
   args.out.write_text(json.dumps({'scope':'paired archived legal stress panels; retained failures not universal correctness','hashes':[sha(f)for f in paths],'rows':rows},indent=2))
if __name__=='__main__':main()
