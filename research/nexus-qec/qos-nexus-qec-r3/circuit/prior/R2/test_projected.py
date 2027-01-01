import json
from pathlib import Path
import pytest
from projected_bound import full_circuit,project,explain_check,graph
from fixed_bound import run
from projected_decoder import matching
P=Path(__file__).resolve().parent
@pytest.mark.parametrize('b',['x','z'])
@pytest.mark.parametrize('d',[3,5])
def test_exact_projection(b,d):
 c,L=full_circuit(b,d);q,ids,info=project(c)
 assert explain_check(c,q)['passed']
 assert sum(info['categorical_location_counts'].values())==sum(v for k,v in L.items() if k!='ticks')
 assert all(len(e) in (1,2) and (not l or len(e)==1) for e,l in q)
def test_rational_factor_tamper(tmp_path):
 g=json.loads((P/'graph-x3.json').read_text());g['graph'][0][-1]-=1
 p=tmp_path/'tamper.json';p.write_text(json.dumps(g))
 with pytest.raises(AssertionError):run(p,K=8)
def test_actual_decoder_and_bound():
 for b in 'xz':
  g=json.loads((P/f'graph-{b}3.json').read_text());r=json.loads((P/f'decoder-{b}3.json').read_text())
  assert matching(g).num_detectors==16 and r['exact_d3_controls']['single_failed']==0
  b13=run(P/f'graph-{b}13.json',K=256);frozen=json.loads((P/f'bound-{b}13.json').read_text())
  assert b13['per_memory_upper']==frozen['per_memory_upper'] and b13['one_basis_target_5e_minus_16_pass']==False
