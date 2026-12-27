import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'/'research'))
from omega_r11_width_study import optimistic_bound,study

def test_borrow_bound_and_interval_certificate():
    scratch=[(840,0,10,'ZERO'),(841,5,15,'HMR'),(842,10,20,'END')]
    gaps=[(3,0,10)]
    r=study(scratch,gaps)
    assert r['original']['peak_slots']==r['remaining']['peak_slots']==2
    assert r['greedy_borrowed']==1
    assert optimistic_bound(scratch,gaps,1)=={'optimistic_peak':2,'optimistic_witness_gate':10,'optimistic_over_capacity_steps':5,'capacity':1}

def test_dirty_matching_reassigns_and_does_not_duplicate():
    from omega_r11_peak_dirty_screen import matching
    graph={0:[5,6],1:[5],2:[6,7]}
    result=matching(graph)
    assert len(result)==3 and len(set(result.values()))==3
    assert all(v in graph[k] for k,v in result.items())
    assert len(matching({0:[1],1:[1]}))==1
