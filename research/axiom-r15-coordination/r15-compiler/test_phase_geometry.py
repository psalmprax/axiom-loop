import unittest,random
from phase_bank import *
from atom_walk import optimize_atoms
from phase_float import optimize_float,commute,float_right,cancel

def sim(g,x):
 p=0
 for op,*v in g:
  if op=='CX':x^=((x>>v[0])&1)<<v[1]
  elif op=='P8':p+=v[1]*((x>>v[0])&1)
  elif op in ('CZ','CCZ'):p+=4*all(x>>j&1 for j in v)
  else:raise ValueError(op)
 return x,p%8

def phase_source(p):
 out=[]
 for m,c in p.items():
  vs=list(bits(m));t=vs[0];g=[('CX',j,t) for j in vs[1:]];out+=g+[('P8',t,c)]+g[::-1]
 return out
class Tests(unittest.TestCase):
 def test_rectangular_bank_and_scratch(self):
  r=random.Random(15)
  for n in range(3,8):
   for _ in range(5):
    p={}
    while len(p)<min(4,n):
     m=r.randrange(1,1<<n)
     if rank(list(p)+[m])>len(p):p[m]=r.randrange(1,8)
    g=phase_source(p);P=pivot_columns(columns(list(p),n),len(p),list(range(n)));c,_=bank_candidate(n,p,P,cheap=True);verify(n,g,c)
    for x in range(1<<n):self.assertEqual(sim(g,x),sim(c,x))
 def test_selective_with_dependent_parities(self):
  r=random.Random(215)
  for n in range(3,7):
   for _ in range(6):
    p={m:r.randrange(1,8) for m in r.sample(range(1,1<<n),min(8,(1<<n)-1))};g=phase_source(p)
    for b in (1,3,5):
     c,t=selective_route(n,p,block=b,mode=b%4);verify(n,g,c)
     for x in range(1<<n):self.assertEqual(sim(g,x),sim(c,x))
 def test_graph_atom_walk(self):
  # Native CZ/CCZ phases need coexisting coordinate pairs/triples.
  g=[('CX',0,1),('CZ',1,2),('P8',1,3),('CX',2,1),('CCZ',0,1,2),('CX',2,1),('CX',0,1)]
  c,r=optimize_atoms(3,g,beam=128);verify(3,g,c)
  for x in range(8):self.assertEqual(sim(g,x),sim(c,x))
 def test_dependency_float_random(self):
  r=random.Random(151)
  for n in range(3,8):
   for _ in range(20):
    g=[]
    for _ in range(18):
     op=r.choice(('CX','P8','CZ','CCZ'));g.append((op,r.randrange(n),r.randrange(1,8)) if op=='P8' else (op,*r.sample(range(n),3 if op=='CCZ' else 2)))
    a,_=float_right(g);b,_=cancel(a)
    for x in range(1<<n):self.assertEqual(sim(g,x),sim(b,x))
  self.assertFalse(commute(('CX',0,1),('P8',1,3)));self.assertTrue(commute(('CX',0,1),('P8',0,3)))
 def test_negative_corruption(self):
  p={3:1,5:7,6:3};g=phase_source(p);c,r=optimize_selective(3,g)
  with self.assertRaises(ArithmeticError):verify(3,g,c+[('P8',0,1)])
  with self.assertRaises(ArithmeticError):verify(3,g,c+[('CX',0,1)])
 def test_tour_cost_and_rectangular_parity(self):
  cost,path=tour(1,(3,5,7));self.assertEqual(cost,4)
  ctrl=[0,1,2,3];patterns={3:[4,5],7:[6],13:[4],15:[5]};g=group_route(ctrl,patterns,seed=1,mode=1)
  for x in range(128):
   q=x
   for m,ts in patterns.items():
    for t in ts:q^=((x&m).bit_count()&1)<<t
   self.assertEqual(sim(g,x),(q,0))
if __name__=='__main__':unittest.main()
