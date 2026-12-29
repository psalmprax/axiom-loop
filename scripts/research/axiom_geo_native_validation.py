"""Original Kickmix simulator validation for entire signed reversible channels."""
import argparse,json,random
from pathlib import Path
import numpy as np
import kickmix as km
from axiom_loop.geometry.charts import Certificate,verify,anf_baseline
from axiom_loop.geometry.reversible import compile_certificate
from axiom_geo_seed import seed,read_result
def fromdict(d):return Certificate(d['input_bits'],tuple(map(tuple,d['gates'])),tuple(d['outputs']))
def check(cert,target,rng,shots=256):
    assert verify(cert,target);text,res=compile_certificate(cert);circ=km.Circuit(text)
    n=cert.input_bits;no=len(cert.outputs);N=res['total_qubits']
    # Four distinct dirty output assignments per input at six bits, more for
    # smaller domains. Original simulator measurement seed independent per batch.
    vals=[i%(1<<n)for i in range(shots)]
    inputs=np.array([[(v>>i)&1 for v in vals]for i in range(n)],dtype=bool)
    dirty=np.array([[rng.randrange(2) for _ in vals]for _ in range(no)],dtype=bool)
    want=dirty^np.array([[(t>>v)&1 for v in vals]for t in target],dtype=bool)
    sim=km.Simulator(batch_size=shots,seed=rng.randrange(1<<32),counting_operations=True);sim.use_same_registers_as(circ)
    q=lambda i:km.array([km.q(j)for j in i])
    sim.write_across_shots(q(range(n)),inputs);sim.write_across_shots(q(range(n,n+no)),dirty);sim.do(circ)
    assert np.array_equal(sim.read_across_shots(q(range(n))),inputs)
    assert np.array_equal(sim.read_across_shots(q(range(n,n+no))),want)
    if N>n+no:assert not np.any(sim.read_across_shots(q(range(n+no,N))))
    assert not np.any(sim.read_phase_flipped_across_shots())
    active=int(sim.operation_statistics().num_toffoli_like);assert active==shots*res['toffoli_like']
    return dict(**res,shots=shots,actual_active_per_shot=active/shots,value_errors=0,phase_errors=0,restoration_errors=0)
def main(o):
    rng=random.Random(530432);rows=[]
    for r in json.loads(Path(o.benchmark).read_text())['rows']:
        c=fromdict(r['certificate']);base=anf_baseline(c.input_bits,r['target'])
        shotseed=rng.randrange(1<<32);rows.append(dict(kind='heldout',candidate=check(c,r['target'],random.Random(shotseed)),baseline=check(base,r['target'],random.Random(shotseed))))
    for r in json.loads(Path(o.fields).read_text()):
        target=r['target'];base=fromdict(r['baseline'])
        c0=min((v for v in r['variants'].values()if v['certificate']),key=lambda v:v['count'])
        shotseed=rng.randrange(1<<32);rows.append(dict(kind='field',bits=r['bits'],modulus=r['modulus'],candidate=check(fromdict(c0['certificate']),target,random.Random(shotseed)),baseline=check(base,target,random.Random(shotseed))))
    cert,tgt=seed(o.scaffold);c=read_result(o.gf64,tgt)
    shotseed=rng.randrange(1<<32);rows.append(dict(kind='GF64-sourced-inverse',candidate=check(c,tgt,random.Random(shotseed)),baseline=check(cert,tgt,random.Random(shotseed))))
    result=dict(rows=rows,simulator='original Kickmix Python extension', total_channels=len(rows)*2,
        shots=sum(x['candidate']['shots']+x['baseline']['shots']for x in rows),candidate_active_sum=sum(x['candidate']['actual_active_per_shot']for x in rows),baseline_active_sum=sum(x['baseline']['actual_active_per_shot']for x in rows))
    Path(o.output).write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k!='rows'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('benchmark');p.add_argument('fields');p.add_argument('scaffold');p.add_argument('gf64');p.add_argument('output');main(p.parse_args())
