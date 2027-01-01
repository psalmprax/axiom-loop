"""Full native wrapper and original verifier core replay; fixed chart before fresh draws."""
from reciprocal import *
import struct
def digest(a):return hashlib.sha256(np.packbits(np.asarray(a).reshape(-1)).tobytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('candidate',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--seed',type=int,default=301230114500);ap.add_argument('--shots',type=int,default=102400);ap.add_argument('--batch',type=int,default=2048);ap.add_argument('--stress',action='store_true');args=ap.parse_args()
 assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
 assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
 spec=off.ProblemSpecDQI.benchmark_instance(num_shots=args.shots);pr=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2;tables=off.FieldTables(km.GF2Field(spec.degree))
 assert np.array_equal(A,tables.antilog)
 c=km.Circuit.from_file(str(args.candidate),format='kmb')
 q,m,a=off.validate_registers(c,spec);q,m,a=km.array(q),km.array(m),km.array(a)
 seq=np.random.SeedSequence(args.seed,pool_size=8).generate_state(8*(args.shots//args.batch),dtype=np.uint64).reshape(-1,2,4)
 rows=[]
 def run(s,b,y,seed):
  sim=km.Simulator(batch_size=len(y),debug_print=False,counting_operations=True,seed=seed);sim.use_same_registers_as(c)
  qi=off.to_bits(s,12);bi=off.to_bits(b,12)
  sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.perf_counter();sim.do(c)
  qo=sim.read_across_shots(q);ao=sim.read_across_shots(a);mo=sim.read_across_shots(m);phase=sim.read_phase_flipped_across_shots()
  v=(qo^qi).any(axis=0)|ao.any(axis=0);raw=phase^y;mm=(mo^bi).any(axis=0);st=sim.operation_statistics()
  return {'value_errors':int(v.sum()),'exclusive_phase_errors':int((raw&~v).sum()),'raw_phase_errors':int(raw.sum()),'mask_errors':int(mm.sum()),'ancilla_errors':int(ao.any(axis=0).sum()),'value':np.flatnonzero(v).tolist(),'phase':np.flatnonzero(raw&~v).tolist(),'raw_phase':np.flatnonzero(raw).tolist(),'mask':np.flatnonzero(mm).tolist(),'T':int(st.num_toffoli_like),'instructions':int(st.num_instructions),'seconds':time.perf_counter()-t,'input_digest':digest(qi),'mask_input_digest':digest(bi),'output_digest':digest(qo),'mask_digest':digest(mo),'phase_digest':digest(phase),'ancilla_digest':digest(ao)}
 if args.stress:
  for label,panel in [('frozen',ROOT/'assets/narrow-delivery/chart/frozen.npz'),('independent',ROOT/'assets/narrow-delivery/peer/independent-stress-panel.npz'),('fresh',None)]:
   if panel:
    z=np.load(panel);s,b,y=[z[k]for k in ('syndrome','mask','phase')]
   else:s,b,y=fresh(20261231145571,720)
   for seed in [548920,873198]:
    r=run(s,b,y,seed);rows.append({'label':label,'seed':seed,'shots':len(y),**r});print(label,seed,r['value_errors'],r['exclusive_phase_errors'],r['mask_errors'],flush=True)
    args.out.write_text(json.dumps({'source_sha':sha(args.source),'candidate_sha':sha(args.candidate),'width':c.num_qubits,'rows':rows},indent=2))
 else:
  srcsha=sha(args.source);candsha=sha(args.candidate)
  for i,sq in enumerate(seq):
   rg,rs=[int.from_bytes(x,'little')for x in sq];s,b,y=off.sample_shots(spec,tables,np.random.default_rng(rg),args.batch,pr);r=run(s,b,y,rs)
   rows.append({'batch':i,'shots':len(y),'rng':rg,'simseed':rs,**r});n=sum(r['shots']for r in rows);k=sum(r['value_errors']+r['exclusive_phase_errors']for r in rows);T=sum(r['T']for r in rows);eps=off.clopper_pearson_upper_bound(k,n,log2_delta=off.DEFAULT_LOG2_DELTA);score=float(off.repetition_overhead(eps)*c.num_qubits**2*T/n) if eps<1/16 else None
   print(i+1,len(seq),k,r['value_errors'],r['exclusive_phase_errors'],r['mask_errors'],r['T'],round(r['seconds'],2),flush=True)
   args.out.write_text(json.dumps({'scope':'full pinned original verifier core; no hosted leaderboard/full CLI','source_sha':srcsha,'candidate_sha':candsha,'width':c.num_qubits,'seed':args.seed,'requested_shots':args.shots,'shots':n,'errors':k,'mask_errors':sum(r['mask_errors']for r in rows),'T':T,'score':score,'rows':rows},indent=2))
if __name__=='__main__':main()
