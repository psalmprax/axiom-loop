"""Exact resource and logical gauge accounting for selected two-level code."""
from pathlib import Path
import sys,json,itertools
P=Path(__file__).parent;R=P.parents[1];sys.path.insert(0,str(R/'qos-nexus-qec/rate-bound'))
from bch_codes import in_span,dot
def run():
 d=json.loads((P/'matrices.json').read_text());a=d['base'];b=d['punctured'];z=json.loads((P/'search.json').read_text())['selected'];N=z['blocks']
 assert z['block_n']==a['n']*b['n'] and z['block_k']==a['k']*b['k']
 checks=b['n']*2*a['r']+a['k']*2*b['r'];assert checks==z['block_n']-z['block_k']
 H=a['H'];steps=[0]+H+[x^y for x,y in itertools.combinations(H,2)];visits=0;gauge={}
 for key in ('logical_X','logical_Z'):
  out=[]
  for x in a[key]:
   y=x
   for _ in range(len(H)):
    new=min((y^s for s in steps),key=lambda q:(q.bit_count(),q));visits+=len(steps)
    if new.bit_count()>=y.bit_count():break
    y=new
   assert in_span(H,x^y);out.append(y)
  gauge[key]=out
 assert all(dot(x,y)==(i==j)for i,x in enumerate(gauge['logical_X'])for j,y in enumerate(gauge['logical_Z']))
 def metric(a0):
  cnot=b['n']*2*sum(v.bit_count()for v in H)+sum(v.bit_count()for v in b['H'])*(sum(v.bit_count()for v in a0['logical_X'])+sum(v.bit_count()for v in a0['logical_Z']))
  maxw=max(max(v.bit_count()for v in H),max(v.bit_count()for v in b['H'])*max(v.bit_count()for v in a0['logical_X']+a0['logical_Z']))
  return dict(ideal_full_round_CNOTs=N*cnot,max_check_weight=maxw,full_13round_ideal_CNOTs=13*N*cnot)
 out=dict(passed=True,data=z['data'],ancilla_one_per_independent_check=z['ancilla'],total=z['total'],blocks=N,padded_logical=N*z['block_k'],independent_checks_per_block=checks,source_extraction=metric(a),gauge_extraction=metric(gauge),actual_gauge_visits=visits,inner_gauged_logical_X=gauge['logical_X'],inner_gauged_logical_Z=gauge['logical_Z'],scope='Exact lifted stabilizer count and ideal parity-star extraction gate accounting including one ancilla/check; bounded logical quotient gauge on inner reps preserving labels. High-weight extraction not fault-tolerant and endpoint decoder needs no active extraction. No hardware depth or fault propagation claim.')
 (P/'accounting.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print({k:v for k,v in out.items()if not k.startswith('inner_gauged')})
if __name__=='__main__':run()
