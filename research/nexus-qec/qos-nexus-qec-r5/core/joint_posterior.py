"""Combine native-X planar extraction with independently built order-three decoder."""
from joint import *
sys.path.insert(0,str(D/'decoder'))
from api import decode_circuit

def main():
 rows=[];out=D/'core/joint_posterior.json';n=200000
 for d in (3,5):
  for b in 'xz':
   for mul in (1,2):
    p=mul/(999+mul)
    for native in (False,True):
     seed=671120+d*100+(b=='z')*40+mul*4+native
     schedule.P=p;c,counts=schedule.noisy(schedule.ideal(b,d,direct=native));sampler=c.compile_detector_sampler(seed=seed);ds,obs=sampler.sample(n,separate_observables=True,bit_packed=True)
     t=time.monotonic();ans=decode_circuit(c,ds,seed);errors={k:ans[k]!=obs[:,0]for k in ('correlated','order2','order3')};results={k:stats(e.sum(),n)for k,e in errors.items()};discord={}
     for base in ('correlated','order2'):
      a=int((errors[base]&~errors['order3']).sum());z=int((errors['order3']&~errors[base]).sum());discord[base]={'order3_only_correct':a,'base_only_correct':z,'exact_p':float(binomtest(a,a+z,.5).pvalue)if a+z else 1}
     row=dict(distance=d,basis=b,p=p,native_x=native,counts=counts,seed=seed,source_sha256=sha(c),syndrome_sha256=hashlib.sha256(ds.tobytes()).hexdigest(),observation_sha256=hashlib.sha256(obs.tobytes()).hexdigest(),predictions={k:hashlib.sha256(ans[k].tobytes()).hexdigest()for k in errors},results=results,discordances=discord,catalogue=ans['catalogue'],unique_syndromes=ans['unique_syndromes'],runtime_s=time.monotonic()-t)
     rows.append(row);out.write_text(json.dumps({'campaign_id':json.loads((D/'campaign.json').read_text())['problem_id'],'passed':len(rows)==16,'scope':'finite actual circuit-noise simulation with same-shot decoder comparisons; native X primitive assumption; posterior truncation order three not certified optimal','rows':rows},indent=2)+'\n');print(d,b,mul,native,{k:v['fails']for k,v in results.items()},flush=True)
if __name__=='__main__':main()
