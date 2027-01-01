import itertools,random
import pytest
from optimizer import optimize,optimize_circuit,rank_reduce,verify_component,independent_rank

def basis(gates,x):
 for g in gates:
  if g[0]=='X':x^=1<<g[1]
  elif g[0]=='CX':x^=((x>>g[1])&1)<<g[2]
  elif g[0]=='CCX':x^=(((x>>g[1])&(x>>g[2]))&1)<<g[3]
  elif g[0]=='SWAP':x^=(((x>>g[1])^(x>>g[2]))&1)*((1<<g[1])|(1<<g[2]))
  else:raise ValueError(g)
 return x

def assert_eq(n,a,b):assert [basis(a,x)for x in range(1<<n)]==[basis(b,x)for x in range(1<<n)]

def nonlinear_dimension(n,gates):
 # Independent exhaustive truth-table Möbius transform and quotient rank of
 # all degree>=2 output coordinate functions. Not the compiler's matrix.
 coeff=[0]*n
 for j in range(n):
  t=[(basis(gates,x)>>j)&1 for x in range(1<<n)]
  for i in range(n):
   for x in range(1<<n):
    if x>>i&1:t[x]^=t[x^(1<<i)]
  for x,v in enumerate(t):
   if v and x.bit_count()>=2:coeff[j]|=1<<x
 span={}
 for v in coeff:
  while v:
   p=v.bit_length()-1
   if p not in span:span[p]=v;break
   v^=span[p]
 return len(span)

def test_exact_random_bilinear_and_lower_bound():
 rng=random.Random(1419)
 for _ in range(64):
  m,n=3,3;c=0;I=[1,2,3];O=[4,5,6];rows=[rng.randrange(8)for _ in O]
  src=[['CCX',c,x,y]for row,y in zip(rows,O)for i,x in enumerate(I)if row>>i&1];rng.shuffle(src)
  r=optimize(7,src);cand=r['gates'];assert_eq(7,src,cand);assert_eq(7,src,r['strong_gates']);assert sum(g[0]=='CCX'for g in cand)==nonlinear_dimension(7,src)==independent_rank(rows,m)

def test_dependency_barriers_random_hard_cases():
 rng=random.Random(202612311551)
 for _ in range(40):
  n=7;src=[]
  for j in range(22):
   op=rng.choice(['CCX','CCX','CCX','CX','X'])
   src.append([op,*rng.sample(range(n),{'CCX':3,'CX':2,'X':1}[op])])
  r=optimize(n,src);assert_eq(n,src,r['gates']);assert_eq(n,src,r['strong_gates'])

def test_shared_control_cancel_and_ambiguity():
 src=[['CCX',0,1,2],['CCX',1,0,2],['CCX',0,2,3],['CCX',0,3,4],['CCX',0,2,4]]
 r=optimize(5,src);assert_eq(5,src,r['gates']);assert r['receipt']['duplicate_ccx_cancelled']==2

def test_full_rank_not_fake_gain():
 src=[['CCX',0,i,i+4]for i in range(1,5)]
 r=optimize(9,src);assert r['receipt']['candidate_counts']['CCX']==4;assert nonlinear_dimension(9,src)==4;assert_eq(9,src,r['gates'])

def test_wire_permutation_invariance():
 src=[['CCX',0,a,b]for a in [1,2,3]for b in [4,5,6]];rng=random.Random(3);p=list(range(7));rng.shuffle(p);perm=[[g[0],*[p[x]for x in g[1:]]]for g in src]
 r=optimize(7,perm);assert r['receipt']['candidate_counts']['CCX']==1;assert_eq(7,perm,r['gates'])

def test_component_cap_fails_closed():
 src=[['CCX',0,i,j]for i in range(1,4)for j in range(4,7)];r=optimize(7,src,max_component=2);assert r['receipt']['skipped_components']==1;assert_eq(7,src,r['gates'])

def test_independent_mutation_rejected():
 c=0;I=[1,2];O=[3,4];rows=[3,3];g,_=rank_reduce(c,I,O,rows);i=next(i for i,x in enumerate(g)if x[0]=='CCX')
 with pytest.raises(AssertionError):verify_component(c,I,O,rows,g[:i]+g[i+1:])

def test_ir_validation_and_barriers():
 r=optimize_circuit({'version':'qos.circuit.v1','qubits':5,'gates':[['H',0],['CCX',0,1,2],['CCX',0,1,3],['Z',4]],'measure':[0,4]});assert r['circuit']['gates'][0]==['H',0] and r['circuit']['gates'][-1]==['Z',4] and r['circuit']['measure']==[0,4]
 for g in [[['CCX',0,0,2]],[['CCX',0,1,5]],[['NOPE',0]],[['CX',0,True]]]:
  with pytest.raises(ValueError):optimize(5,g)
 with pytest.raises(ValueError):optimize_circuit({'version':'bad','qubits':3,'gates':[],'measure':[]})
 with pytest.raises(ValueError):optimize_circuit({'version':'qos.circuit.v1','qubits':3,'gates':[],'measure':[0,0]})

def test_coherent_permutation_amplitudes_exact():
 # No floating-point gate multiplication: compare complex amplitudes under
 # the two exact basis permutations for an arbitrary (entangled) vector.
 rng=random.Random(786);n=7;src=[['CCX',0,i,j]for i in [1,2,3]for j in [4,5,6]];cand=optimize(n,src)['gates'];vec=[complex(rng.random(),rng.random())for _ in range(1<<n)]
 def perm(g):
  y=[None]*len(vec)
  for i,a in enumerate(vec):y[basis(g,i)]=a
  return y
 assert perm(src)==perm(cand)
