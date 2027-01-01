"""Fail-closed NEXUS admission for exact circuit-memory risk budgets.

This layer is deliberately not a decoder: it composes already verified risk
contracts with a union bound, and refuses to substitute endpoint or sampled
results for circuit proof. An exact composed risk is still model-specific.
"""
from fractions import Fraction
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parents[1]
TARGET=Fraction(1,10**23)
MODES={'fresh_basis_memory','live_quantum_memory','logical_gate'}
BASES={'x','z'}
NOISE='independent_categorical_pauli_p001_gate_idle_reset_readout'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fraction(x):
 if type(x) not in (str,int):raise ValueError('risk must be represented exactly')
 q=Fraction(x)
 if not 0<=q<=1:raise ValueError('not a probability')
 return q

def positive(x):
 if type(x)is not int or x<=0:raise ValueError('positive integer required')
 return x

def mint_prior(r4):
 """Explicit reviewed R4 adapter; binds exact evidence and preserves basis scope."""
 r4=Path(r4)
 # The old d31 only has X. Never infer Z from symmetry.
 allowed={'x13':('block-x13.json',13,'x','0.007410087405748892','bac92f4f9487eb465a39a1a6a93e9d11e3407fcd1c01b89c8b7ee070c33f4d73'),
          'z13':('block-z13.json',13,'z','0.0073787887367049105','3fcea9fdfc8b10e3dfb7fe84a549cad70db98a674b9031717c2957661710527e'),
          'x31':('two-triangle-x31.json',31,'x','0.000021146721928624053','a882f1229532c08782585e3956c20852a6d5c5720548569f8bb7732bf22ea8f8')}
 out={}
 for key,(filename,d,b,display,digest) in allowed.items():
  p=r4/'circuit'/filename
  if sha(p)!=digest:raise ValueError('prior evidence content does not match frozen R4 digest')
  v=json.loads(p.read_text());assert v['passed'] is True and v['distance']==d and v['basis']==b
  assert abs(float(fraction(v['per_memory_upper']))-float(display))<1e-16
  assert v['physical_qubits']==2*d*d-1
  out[key]={'id':'r4-'+key,'mode':'fresh_basis_memory','noise':NOISE,'distance':d,'basis':b,'rounds':d,
           'physical_qubits':v['physical_qubits'],'logical_capacity':1,'risk_upper':str(fraction(v['per_memory_upper'])),'evidence_kind':'exact_model_bound','evidence_sha256':sha(p),'source':str(p.relative_to(r4.parent))}
 return out

def evaluate(jobs,registry,target=TARGET):
 """Each job consists of *distinct executions* of one reviewed contract.
 Each execution is independently prepared, observed, and discarded for the
 fresh-basis contract. We do not assume independence for the union bound.
 Different phase times are sequential, jobs within a phase concurrent.
 """
 target=fraction(str(target));total=Fraction(0);per_phase={};logical_rounds=0;qubit_rounds=0;rows=[];seen=set()
 if not jobs:raise ValueError('empty workload')
 for job in jobs:
  if job['name'] in seen:raise ValueError('duplicate job')
  seen.add(job['name']);mode=job['mode'];risk_context=job['noise'];basis=job.get('basis');certificate=registry.get(job['certificate'])
  if certificate is None:raise ValueError('unknown certificate')
  if mode not in MODES or certificate['mode']!=mode:raise ValueError('operation/semantic mismatch')
  if risk_context!=certificate['noise']:raise ValueError('noise mismatch')
  if certificate['evidence_kind']!='exact_model_bound':raise ValueError('empirical/surrogate evidence cannot certify target')
  if basis not in BASES or basis!=certificate['basis']:raise ValueError('basis mismatch or not audited')
  if positive(job['rounds'])!=positive(certificate['rounds']):raise ValueError('duration mismatch')
  if not isinstance(job['phase'],str) or not job['phase']:raise ValueError('missing concurrency phase')
  parallel=positive(job['parallel']);repetitions=positive(job['repetitions']);physical=positive(certificate['physical_qubits']);logical=positive(certificate['logical_capacity']);n=parallel*repetitions
  component=n*fraction(certificate['risk_upper']);total+=component
  per_phase[job['phase']]=per_phase.get(job['phase'],0)+parallel*physical
  logical_rounds+=n*logical*job['rounds'];qubit_rounds+=n*physical*job['rounds']
  rows.append({'job':job['name'],'certificate':certificate['id'],'executions':n,'component_upper':str(component),'evidence_sha256':certificate['evidence_sha256']})
 return {'verified_model_union_upper':str(min(Fraction(1),total)),'uncapped_union_upper':str(total),'target':str(target),'target_met':total<=target,'per_execution_equal_budget':str(target/sum(r['executions'] for r in rows)),'peak_modeled_physical_qubits':max(per_phase.values()),'modeled_qubit_rounds':qubit_rounds,'logical_basis_rounds':logical_rounds,'components':rows,'scope':'union of modeled fresh-basis terminal executions; no hardware claim; no live arbitrary-state gates'}

def job(name,basis,certificate,parallel=10_000_000,rounds=13,repetitions=1,phase=None):
 return {'name':name,'basis':basis,'certificate':certificate,'mode':'fresh_basis_memory','noise':NOISE,'rounds':rounds,'parallel':parallel,'repetitions':repetitions,'phase':phase or name}

def main():
 registry=mint_prior(D.parent/'qos-nexus-qec-r4')
 result={'campaign_id':json.loads((D/'campaign.json').read_text())['problem_id'],'registry':registry,'prior_both_basis_d13':evaluate([job('X','x','x13'),job('Z','z','z13')],registry),'prior_d31_X_only':evaluate([job('X','x','x31',rounds=31)],registry),'target_equal_share_10M_2basis':str(TARGET/20_000_000),'target_equal_share_10M_2basis_1000_executions':str(TARGET/(20_000_000*1000))}
 print(json.dumps(result,indent=2));(D/'core'/'budget.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
