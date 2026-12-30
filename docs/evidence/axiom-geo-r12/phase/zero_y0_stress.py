"""Held-out 32-shot zero-Y0 panel (16 targeted and 16 nearby controls).
Panel generation supplied by norm8 agent; use same seed and model, separate
from frozen192 and official score distributions.
"""
import argparse,random,hashlib,json
from pathlib import Path
import numpy as np
import kickmix as km
import v8_model as V
from dqi import verify_submission_dqi as official
M=V.M;V.FIRST_TEST=1;SEED=30123002;SIM_SEED=30123003

def panel():
 r=random.Random(SEED)
 def build(ps):
  roots=[M.EXP[p]for p in ps];Y=[V.data8(M.syndromes({x:1}))[1][0][0]for x in roots];a,b=Y[-2];c,d=Y[-1];det=M.mul(a,d)^M.mul(b,c);assert det
  while True:
   vals=[r.randrange(1,4096)for _ in roots[:-2]];u=v=0
   for e,(x,y)in zip(vals,Y):u^=M.mul(e,x);v^=M.mul(e,y)
   e1=M.div(M.mul(u,d)^M.mul(v,c),det);e2=M.div(M.mul(a,v)^M.mul(b,u),det)
   if e1 and e2:break
  vals.extend([e1,e2]);return vals
 rows=[([12,123,1234],[1767,3756,3697])]
 for w,num in [(3,7),(4,4),(5,4)]:
  for _ in range(num):ps=r.sample(range(4095),w);rows.append((ps,build(ps)))
 panel=[]
 for ps,vals in rows:
  panel.append((ps,vals,True));vv=vals.copy();vv[0]^=1 if vv[0]!=1 else 2;panel.append((ps,vv,False))
 syn=np.zeros((len(panel),70),dtype=np.int64);mbuc=np.zeros((len(panel),4095),dtype=np.int64);expect=np.zeros(len(panel),bool);meta=[]
 for i,(ps,vals,zero)in enumerate(panel):
  err={M.EXP[p]:e for p,e in zip(ps,vals)};S=M.syndromes(err);assert (V.data8(S)[1][0][0]==(0,0))==zero
  syn[i]=[S[k+1]for k in range(70)];mbuc[i]=[r.randrange(4096)for _ in range(4095)];expect[i]=sum((e&int(mbuc[i,p])).bit_count()for p,e in zip(ps,vals))%2==1
  meta.append(dict(index=i,zero_Y0=zero,weight=len(ps),error_positions=ps,error_values=vals,expected_phase=bool(expect[i])))
 h=hashlib.sha256()
 for a in (syn,mbuc,expect):h.update(a.tobytes())
 return syn,mbuc,expect,meta,h.hexdigest()

def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('circuit',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args();syn,mbuc,expect,meta,digest=panel();c=km.Circuit.from_file(str(a.circuit),format='kmb');spec=official.ProblemSpecDQI.benchmark_instance(num_shots=len(syn));sq,cb,anc=official.validate_registers(c,spec);qs,bs=km.array(sq),km.array(cb);q_in=official.to_bits(syn,spec.degree);sim=km.Simulator(batch_size=len(syn),debug_print=False,counting_operations=True,seed=SIM_SEED);sim.use_same_registers_as(c);sim.write_across_shots(qs,q_in);sim.write_across_shots(bs,official.to_bits(mbuc,spec.degree));sim.do(c);phase=sim.read_phase_flipped_across_shots();q_diff=sim.read_across_shots(qs)^q_in;junk=sim.read_across_shots(anc);val=q_diff.any(axis=0)|junk.any(axis=0);raw=phase^expect
 for i,r in enumerate(meta):r.update(syndrome_diff=int(q_diff[:,i].sum()),scratch_junk=int(junk[:,i].sum()),phase_observed=bool(phase[i]),value_error=bool(val[i]),raw_phase_error=bool(raw[i]))
 groups={str(z):dict(shots=sum(m['zero_Y0']==z for m in meta),value_errors=sum(m['value_error']for m in meta if m['zero_Y0']==z),raw_phase_errors=sum(m['raw_phase_error']for m in meta if m['zero_Y0']==z))for z in (True,False)}
 out=dict(circuit_sha256=sha(a.circuit),panel_sha256=digest,kickmix_sha256=sha(km.__file__),verifier_sha256=sha(official.__file__),seed=SEED,sim_seed=SIM_SEED,shots=len(meta),value_errors=int(val.sum()),raw_phase_errors=int(raw.sum()),exclusive_phase_errors=int((raw&~val).sum()),groups=groups,rows=meta);a.receipt.write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'},flush=True)
