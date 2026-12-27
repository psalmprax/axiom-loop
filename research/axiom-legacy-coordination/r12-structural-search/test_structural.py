import unittest,random
from structural_search import *
class Test(unittest.TestCase):
 def test_control_substitution_and_cache(self):
  # Two distinct terms with identical target share one control parity.
  g=[('CCX',0,1,3),('CCX',0,2,3)];m=SearchMemory();c,r=optimize_block(g,m);cert=verify_symbolic_reversible_synthesis(4,g,c);self.assertEqual(local.metrics(4,c)['weighted_cost'],9);self.assertTrue(cert['absolute_phase_preserved']);self.assertFalse(r['cache_hit']);c2,r2=optimize_block(g,m);self.assertTrue(r2['cache_hit']);self.assertEqual(c,c2)
 def test_many_random_control_target_substitutions(self):
  rng=random.Random(1203901)
  for n in range(5,9):
   ctrl=list(range(n//2));tgt=list(range(n//2,n));ch=Chart(len(ctrl),len(tgt))
   for _ in range(20):
    c=tuple(rng.randrange(1<<len(tgt)) for m in ch.monos);path=[];d=c
    for k in range(6):
     mode=rng.choice(['c','t']);u,v=rng.sample(range(ch.nc if mode=='c' else ch.nt),2);move=(mode,u,v);path.append(move);d=ch.transform(d,move)
    f=emit_transform(path,ctrl,tgt);verify_symbolic_reversible_synthesis(n,ch.emit(c,ctrl,tgt),f+ch.emit(d,ctrl,tgt)+f[::-1])
 def test_negative_cache(self):
  m=SearchMemory();g=[('CCX',0,1,2)];c,r=optimize_block(g,m);c2,r2=optimize_block(g,m);self.assertEqual(r['moves'],());self.assertEqual(m.negative_hits,1)
 def test_invalid_prior(self):
  with self.assertRaises(ValueError):compile_structural(3,[('CCX',0,1,2)],[])
if __name__=='__main__':unittest.main()
