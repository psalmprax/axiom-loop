import random,pytest
from optimizer import verify_component,independent_rank
from optimizer_v2 import optimize as v2
from optimizer_v3 import precondition, optimize, cancel_frames, optimize_circuit
from benchmark import replay

def test_random_exact():
 rng=random.Random(99503)
 for i in range(250):
  m=rng.randrange(1,10);n=rng.randrange(1,10)
  rows=[rng.randrange(1<<m)for _ in range(n)]
  I=list(range(m));O=list(range(m,m+n));c=m+n
  for p,th in [('first',0),('minsum',0),('markowitz',3)]:
   g,r=precondition(c,I,O,rows,p,th)
   assert r==independent_rank(rows,m)
   verify_component(c,I,O,rows,g)
   verify_component(c,I,O,rows,cancel_frames(g))
   if r:
    index=next(i for i,x in enumerate(g)if x[0]=='CCX')
    with pytest.raises(AssertionError):verify_component(c,I,O,rows,g[:index]+g[index+1:])
def test_commutation_adversarial():
 g=[['CX',0,1],['CCX',0,2,3],['CX',0,1]];assert cancel_frames(g)==[g[1]]
 g=[['CX',0,1],['CCX',1,2,3],['CX',0,1]];assert cancel_frames(g)==g
 g=[['CX',0,1],['CCX',2,3,0],['CX',0,1]];assert cancel_frames(g)==g
def test_portfolio_and_dirty():
 rng=random.Random(679)
 for _ in range(80):
  m=6;n=5;c=m+n;rows=[rng.randrange(1<<m)for _ in range(n)]
  g=[['CCX',c,j,m+i]for i,row in enumerate(rows)for j in range(m)if row>>j&1]
  a=v2(c+1,g);b=optimize(c+1,g);assert len(b['gates'])<=len(a['gates'])
  assert b['receipt']['candidate_toffoli_like']==a['receipt']['candidate_toffoli_like']
  state=[rng.getrandbits(64)for _ in range(c+1)]
  assert replay(c+1,g,state)==replay(c+1,b['gates'],state)
def test_no_cross_barrier():
 g=[['CCX',0,1,2],['H',1],['CCX',0,1,2]];assert optimize(3,g)['gates']==g
 assert optimize_circuit({'version':'qos.circuit.v1','qubits':3,'gates':g,'measure':[2,0]})['circuit']['measure']==[2,0]
 with pytest.raises(ValueError):optimize(3,[['CCX',1,1,0]])
 with pytest.raises(ValueError):optimize(3,g,max_component=1000)
