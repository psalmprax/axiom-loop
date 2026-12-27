"""Independent exact GTC projective readout of APEDP-certified replacement.

Interference sandwich uses common H/T/CX wrappers. Absolute phase equality
is from phase-free ANF proof, not inferred from probabilities.
"""
import json,random,time,hashlib
from pathlib import Path
from axiom_gtc.exact_batch_readout import BatchFrameSimulator
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
HERE=Path(__file__).parent

def run():
 data=json.loads((HERE/'results.json').read_text());seed=11023021;rng=random.Random(seed);rows=[]
 for x in data['rows']:
  if x['id'] not in ('fanout_16_671601_1','fanout_32_673201_1','fanout_64_676401_1','fanout_128_6712801_1'):continue
  n=x['n'];g=x['source'];c=x['selected'];proof=verify_symbolic_reversible_synthesis(n,g,c)
  for trial in range(2):
   wires=rng.sample(range(n),3);word=sum(1<<j for j in rng.sample(range(n),min(5,n)))
   before=[['X',j] for j in range(n) if word>>j&1]+[['H',j] for j in wires]+[['T',wires[0]],['CX',wires[0],wires[1]],['S',wires[2]]]
   after=[['H',j] for j in wires]+[['CX',wires[1],wires[2]],['T',wires[2]]]
   results=[]
   for label,arm in [('source',g),('incumbent',x['baseline']),('selected',c)]:
    start=time.perf_counter();s=BatchFrameSimulator(n,max_support=8192,max_steps=10000);s.run(before+arm+after)
    if label=='source':
     # Independent, positive-support samples seed the fixed query set, then
     # include arbitrary Pauli products with X/Y/Z support.
     samples=s.sample_z(16,seed=seed+trial);indices=list(dict.fromkeys(samples+[rng.randrange(1<<n) for _ in range(8)]));paulis=[(1<<q,0) for q in wires]+[(1<<q,1<<q) for q in wires]+[(0,1<<q) for q in wires]+[(sum(1<<q for q in wires),sum(1<<q for q in wires))]
    prob=[v.json() for v in s.basis_probabilities(indices)];exp=[s.pauli_expectation(a,b).json() for a,b in paulis];results.append({'arm':label,'gates':len(arm),'probabilities':prob,'expectations':exp,'norm':s.norm_squared().json(),'elapsed_s':time.perf_counter()-start,'metrics':s.metrics()})
   assert all(results[0][k]==z[k] for z in results[1:] for k in ('probabilities','expectations','norm'))
   rows.append({'id':x['id'],'n':n,'trial':trial,'before':before,'after':after,'indices':indices,'paulis':paulis,'results':results,'proof_status':proof['status']});print(x['id'],trial,len(indices),flush=True)
   (HERE/'coherent-results.json').write_text(json.dumps({'schema':'axiom.r11-coherent-results/v1','seed':seed,'rows':rows},sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
