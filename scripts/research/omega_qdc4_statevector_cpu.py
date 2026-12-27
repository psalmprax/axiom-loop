"""Actual CPU statevector runtime comparison using pinned Qiskit.
Numerical parity is diagnostic; exact admission is from the portfolio receipt.
"""
import argparse,json,time,statistics,platform
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from axiom_gtc.omega_qdc_unitary import native
from axiom_loop.research.omega_qdc_r4 import replay_portfolio

def circuit(n,g):
    qc=QuantumCircuit(n)
    for op,*q in native(g):
        if op.startswith('G'):qc.global_phase+=int(op[1])*np.pi/4
        else:getattr(qc,op.lower())(*q)
    return qc
def study(rows):
    results=[];rng=np.random.default_rng(20261227)
    for x in rows:
        r=x['receipt'];p=r['problem'];n=p['qubits']
        if n>12:continue
        replay_portfolio(r);a=circuit(n,p['gates']);b=circuit(n,r['selected']['gates'])
        v=rng.normal(size=1<<n)+1j*rng.normal(size=1<<n);v/=np.linalg.norm(v);s=Statevector(v);av=s.evolve(a).data;bv=s.evolve(b).data
        err=float(np.linalg.norm(av-bv))
        if err>1e-10:raise ValueError('statevector numerical diagnostic mismatch')
        times=[[],[]]
        for j in range(7):
            for k in (range(2) if j%2==0 else (1,0)):
                t=time.perf_counter_ns();s.evolve((a,b)[k]);times[k].append(time.perf_counter_ns()-t)
        results.append({'case':x['case'],'qubits':n,'error_l2':err,'source_ops':len(p['gates']),'selected_ops':len(r['selected']['gates']),'source_ns':times[0],'selected_ns':times[1],'speedup':statistics.median(times[0])/statistics.median(times[1])})
    return {'cpu_model':next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),platform.processor()),'rows':results,'median_speedup':statistics.median(x['speedup'] for x in results),'faster_cases':sum(x['speedup']>1 for x in results),'max_error':max(x['error_l2'] for x in results)}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('portfolio',type=Path);p.add_argument('out',type=Path);a=p.parse_args();r=study(json.loads(a.portfolio.read_text()));a.out.write_text(json.dumps(r,separators=(',',':'))+'\n');print({k:v for k,v in r.items() if k!='rows'})
