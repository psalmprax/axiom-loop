import random
from optimizer_v2 import optimize,rank_no_swap
from optimizer import rank_reduce,verify_component,independent_rank,optimize as v1
from test_optimizer import assert_eq

def test_3000_random_no_swap_paths():
 rng=random.Random(144)
 for _ in range(1000):
  I=list(range(1,8));O=list(range(8,15));rows=[rng.randrange(128)for _ in O]
  for p in ('first','minsum','markowitz'):
   g,k=rank_no_swap(0,I,O,rows,p);assert k==independent_rank(rows,7);verify_component(0,I,O,rows,g)

def test_v2_never_more_gates_on_random_bilinear_and_barricades():
 rng=random.Random(975)
 for _ in range(100):
  src=[]
  for _ in range(2):
   rows=[rng.randrange(8)for _ in range(3)];g=[['CCX',0,i+1,j+4]for j,row in enumerate(rows)for i in range(3)if row>>i&1];rng.shuffle(g);src.extend(g);src.append(['CX',rng.randrange(3),rng.randrange(3,7)])
  a=v1(7,src);b=optimize(7,src);assert_eq(7,src,b['gates']);assert len(b['gates'])<=len(a['gates']);assert sum(g[0]=='CCX'for g in a['gates'])==sum(g[0]=='CCX'for g in b['gates'])
