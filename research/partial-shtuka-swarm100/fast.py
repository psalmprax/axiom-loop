"""Coverage-priority bounded structural pass, same strict independent gate."""
from functools import lru_cache
import optimizer as O
@lru_cache(maxsize=16384)
def portfolio(A):
 n=len(A);I=tuple(1<<j for j in range(n));g=O.reduce_rows(A,0);h=[(o,b,a)for o,a,b in reversed(O.reduce_rows(O.transpose(A),0))]
 result=[]
 for z in (g,h):
  assert O.rows_apply(A,z)[0]==I
  q=tuple(reversed(z));assert O.rows_apply(I,q)[0]==A;result.append(q)
 return tuple(result)
def optimize(old,rounds=1):
 old=[tuple(x)for x in old];g=[O.canonical(x)for x in old];ref=O.metrics(g);best=g
 # Two directional stamped passes and independent all-affine-only closure.
 O.portfolio=portfolio
 pool=[O.closure(g),O.closure(O.sweep(g)),O.closure(O.sweep(g,True))]
 for h in pool:
  m=O.metrics(h)
  if O.dominates(m,ref) and (len(h),m[2],m[0])<(len(best),O.metrics(best)[2],O.metrics(best)[0]):best=h
 if O.dominates(O.metrics(best),ref):
  v=O.verify_anf(old,best)
  return best,dict(before=ref,after=O.metrics(best),rounds=[dict(round=1,before=ref,after=O.metrics(best),anf_wires=v[0],anf_terms=v[1])],source_anf_verified=True,verified_wires=v[0],verified_terms=v[1],bounded_round_cap=1,plateau=False,coverage_fast=True)
 return old,dict(before=ref,after=ref,rounds=[],source_anf_verified=False,verified_wires=0,verified_terms=0,bounded_round_cap=1,plateau=True,coverage_fast=True)
