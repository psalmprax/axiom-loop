import random
from collections import Counter
import gtc_refeed as g
from dual_chart import transpose_gates,transpose_matrix,precondition,verify_component
from incremental_proof import certify

def C(n,gs):return {'version':'qos.circuit.v1','qubits':n,'gates':list(map(list,gs)),'measure':[]}
def test_pinned_and_random_mixed():
 assert g.pinned_sources()['commit']==g.PIN
 rng=random.Random(920)
 for _ in range(40):
  n=8;src=[]
  for j in range(25):
   op=rng.choice(['CX','CCX']);src.append((op,*rng.sample(range(n),2 if op=='CX'else 3)))
  y,_=g.optimize_block(src,Counter(),{},max_rounds=2)
  assert len(y)<=len(src)and g.countT(y)<=g.countT(src)and certify(C(n,src),C(n,y))['passed']
  state=[rng.getrandbits(64)for i in range(n)];assert g.replay(y,state)==g.replay(src,state)
def test_dual_exact_arbitrary_dirty():
 rng=random.Random(921)
 for _ in range(80):
  m=rng.randrange(2,8);n=rng.randrange(2,8);I=list(range(m));O=list(range(m,m+n));c=m+n;A=[rng.randrange(1<<m)for i in O];AT=transpose_matrix(A,m)
  d,r=precondition(c,O,I,AT,'markowitz',3);x=transpose_gates(d,c);verify_component(c,I,O,A,x)
  y,_=g.optimize_block(x,Counter(),{},max_rounds=1);verify_component(c,I,O,A,y);assert g.countT(y)==r
