import json,math,random
from pathlib import Path
from fractions import Fraction
from search import *
D=Path(__file__).parent
def test_all_orderings_and_pareto():
 r=json.loads((D/'output'/'search-receipt.json').read_bytes());assert r['evaluated_orderings']==sum(7**i for i in range(1,7))==137256
 assert [x['evaluated']for x in r['counts']]==[7**i for i in range(1,7)]
 assert sum(x['capacity_admitted']for x in r['counts'])==31106
 best=r['best_minimum_certified_whole_tile_physical'];assert best['physical_total']==430518879
 assert all(x['physical_total']>=best['physical_total']for x in r['top_20_physical'])
 assert all(a['physical_total']<=b['physical_total']and a['target_joint_scaled']>b['target_joint_scaled']for a,b in zip(r['pareto_physical_vs_joint'],r['pareto_physical_vs_joint'][1:]))
def test_exact_tail_integer_recurrence():
 rng=random.Random(310)
 for _ in range(100):
  n,k,t=rng.choice([(a['n'],a['k'],a['t'])for a in CODES]);p=rng.randrange(0,S+1)
  exact=sum(math.comb(n,i)*p**i*(S-p)**(n-i)for i in range(t+1,n+1));den=S**n
  assert tail(p,n,t)==(exact*S+den-1)//den
def test_final_receipt_pins_and_native():
 f=D/'output'/'bch-r2-receipt.json';r=json.loads(f.read_bytes())
 assert sha(f)=='8e9cc7be407dbab0f115f77471695cac412d8e2f2677d929fd0c3f84acdd8a65'
 assert r['modeled_data_and_syndrome_qubits']==r['physical_data']+r['modeled_syndrome_ancillas']==430518879
 assert r['target_admitted'] and r['full_capacity_admitted']
 assert all(x['result']['target_logical_bits_read']==10_000_000 and x['result']['target_logical_errors']==0 for x in r['native_replays'])
 assert r['adverse_replay']['result']['target_logical_errors']>0
