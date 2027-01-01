import json,math
from fractions import Fraction
from pathlib import Path
from bch_codes import code,row_basis,dot,in_span
from rate_bound import tail,S,ceilfrac,verify_code
D=Path(__file__).parent
def test_exact_field_css_and_distance():
 for m,t in [(3,1),(5,2),(6,2),(6,3),(7,2),(7,3),(7,4)]:
  c=code(m,t);tag=f'n{c["n"]}-t{t}';x=verify_code(tag);assert x['distance']==2*t+1 and x['distance_witness_outside_stabilizer']
def test_fraction_tail_and_monotonic():
 p=(1-Fraction(998,1000)**14)/2
 for n,t in [(7,1),(31,2),(63,3),(127,4)]:
  u=ceilfrac(p);exact=sum(Fraction(math.comb(n,k))*p**k*(1-p)**(n-k)for k in range(t+1,n+1))
  assert Fraction(tail(u,n,t),S)>=exact and tail(u+100,n,t)>=tail(u,n,t)
def test_receipt_controls_and_packing():
 r=json.loads((D/'output'/'rate-bound-receipt.json').read_bytes());a=r['profiles'][0]
 assert a['physical_data']+a['modeled_syndrome_ancillas']==a['modeled_data_and_syndrome_qubits']==367244874
 assert a['logical_capacity']>=10_000_000 and a['strict_lower_error_than_d13_bound'] and a['target_meets_0_05_percent']
 assert all(x['target_logical_bits_read']==10_000_000 and x['target_logical_errors']==0 for x in r['native_full_mixed_replays'])
 assert r['native_adverse_replay']['target_logical_errors']>0 and not r['duplicate_column_negative_control']['passed']
