import unittest,random,itertools
from analyze import spans,terms,calc,parse
from subsets import canonical,cubics,supports,rank
# Import pure helper defs only (research scripts' main blocks intentionally not run here).
from pathlib import Path
src=Path(__file__).with_name('quads.py').read_text().split("x=json.load")[0]
exec(src)
class PhaseMathTest(unittest.TestCase):
 def test_pair_positive(self):
  p=cubics((1,2,4))^cubics((1,2,8));self.assertEqual(p,cubics((1,2,12)));self.assertEqual(supports(p),3)
 def test_three_to_two_positive(self):
  p=cubics((1,2,4))^cubics((1,2,8))^cubics((16,32,64));self.assertEqual(p,cubics((1,2,12))^cubics((16,32,64)));self.assertEqual(supports(p),6)
 def test_direct_sum_counts(self):
  for k in (2,3,4,5):
   p={(3*j,3*j+1,3*j+2)for j in range(k)};self.assertEqual(supports(p),3*k)
   h,z=signature(p,3*k);self.assertEqual(h[2],7*k);self.assertEqual(sum(h.values()),(1<<(3*k))-1)
 def test_grassmannian(self):
  d=allwedge(tuple(1<<j for j in range(6)));self.assertEqual(len(d),1395);self.assertEqual(len(d[frozenset({(0,1,2)})]),3)
 def test_canonical_relabel(self):
  random.seed(1971)
  for _ in range(50):
   f=[tuple(random.randint(1,63)for _ in range(3))for j in range(5)]
   perm=random.sample(range(900),6)
   lift=lambda x:sum(1<<perm[j]for j in range(6)if x>>j&1)
   wrap=lambda w:[(0,0,0,0,j)for j in w]
   self.assertEqual(canonical(wrap(f)),canonical(wrap([tuple(lift(x)for x in r)for r in f])))
   self.assertEqual(rank(list(itertools.chain(*f))),rank(list(itertools.chain(*canonical(wrap(f))))))
 def test_compress_exact(self):
  random.seed(1972)
  for _ in range(40):
   p=set()
   for _ in range(4):p^=cubics([random.randint(1,255)for j in range(3)])
   b=subspace_basis(contraction(p));self.assertEqual(liftpoly(compress(p,b),b),p)
 def test_five_graph_normal_form(self):
   p={(0,1,2),(3,4,5),(6,7,8)}^cubics([1|8|64,2|16|128,4|32|256])
   self.assertEqual(signature(p,9)[0],{4:49,6:294,8:168})
 def test_actual_charts(self):
  import json
  d=json.loads(Path(__file__).with_name('subsets.json').read_text());self.assertEqual({len(x['forms']):len(x['blocks'])for x in d},{25:84,42:6})
  for x in d:
   for n,stats in x['stats'].items():self.assertEqual(sum(stats.values()),__import__('math').comb(len(x['forms']),int(n)))
if __name__=='__main__':unittest.main()
