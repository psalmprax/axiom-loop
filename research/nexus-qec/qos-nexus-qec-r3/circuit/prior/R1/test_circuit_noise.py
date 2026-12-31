import importlib.util,json,hashlib
from pathlib import Path
import numpy as np
import pytest
import stim
from circuit_noise import circuit,phenom,inspect_dem,run,PLAN,SEED,ALPHA
from order2_adapter import table
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
def test_frozen_phenomenological_circuit():
 p=ROOT/'qos-r2/qec/graph_bound.py'
 assert hashlib.sha256(p.read_bytes()).hexdigest()=='5d2f6fc1cbe42988a37cb4d89a01b311027f69563f84ec3318e99d5675bef8c6'
 s=importlib.util.spec_from_file_location('frozen_graph',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 for b in 'xz':
  assert phenom(b,13)==m.make_circuit(b,13)
  assert inspect_dem(phenom(b,13))[2]['raw_hyperedge_mechanisms']==0
@pytest.mark.parametrize('b',['x','z'])
@pytest.mark.parametrize('d',[3,5,7,9,13])
def test_actual_location_noise(b,d):
 c,L=circuit(b,d)
 src=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=d).flattened()
 assert c.without_noise()==src
 assert len(c.get_final_qubit_coordinates())==2*d*d-1
 assert L['gate_2q_locations']==4*d*d*(d-1)
 assert L['ticks']==7*d
 a=0
 for i in c:
  if i.name in ('DEPOLARIZE1','DEPOLARIZE2','X_ERROR','Z_ERROR'):
   assert i.gate_args_copy()==[.001]
   a+=len(i.targets_copy())//(2 if i.name=='DEPOLARIZE2' else 1)
 assert a==sum(v for k,v in L.items() if k!='ticks')
 assert inspect_dem(c)[2]['raw_hyperedge_mechanisms']>0
def test_refusals():
 for args in [('y',3),('x',4)]:
  with pytest.raises(ValueError):circuit(*args)
 with pytest.raises(ValueError):circuit('x',3,profile='bad')
 with pytest.raises(ValueError):circuit('x',3,p=0)
def test_receipt_replay():
 r=run('gate-idle','x',3,1000,123);q=run('gate-idle','x',3,1000,123)
 for k in ('syndrome_sha256','actual_observable_sha256','ordinary_pred_sha256','correlated_pred_sha256','counts'):
  assert r[k]==q[k]
def test_exact_order_two_table():
 for b in 'xz':
  r=json.loads((P/f'census-{b}.json').read_text());q=json.loads((P/f'order2-{b}.json').read_text())
  a=np.asarray(r['event_catalogue'],np.uint32);assert hashlib.sha256(a.tobytes()).hexdigest()==r['event_sha256']
  keys,mass,pred=table(r['event_catalogue'])
  assert hashlib.sha256(keys.tobytes()+mass.tobytes()+pred.tobytes()).hexdigest()==q['integer_table_sha256']
  assert not np.any(pred[np.searchsorted(keys,a[:,2])]!=a[:,3])
  assert q['gtc_vs_integer_table_disagreements']==0
  assert q['prediction_hashes']['integer_order2']==q['prediction_hashes']['gtc_order2']
