"""Stronger sparse cat verification: cover all dangerous single and paired prep X supports.

Every dangerous one-event prep support must trigger at least two distinct flags;
every dangerous two-event support (outside weight≤2 or complement) one flag.
This models prep X supports only, not a proof for all pairs with verification faults.
Actual single-event exhaustive and cancellation-target tests are separate.
"""
from functools import lru_cache
import itertools,math
from select_flags import prep_danger
@lru_cache(None)
def prep_all(w):
 layers=[]
 for level in range(math.ceil(math.log2(w))):
  layers.append([(i,i+(1<<level)) for i in range(min(1<<level,w)) if i+(1<<level)<w])
 all_masks={0}
 for j in range(-1,len(layers)):
  masks=[1<<i for i in range(w)]
  if j>=0:masks += [(1<<i)|(1<<k) for i,k in layers[j]]
  for x in masks:
   for layer in layers[j+1:]:
    for c,t in layer:
     if x>>c&1:x^=1<<t
   all_masks.add(min(x,x^((1<<w)-1)))
 return tuple(sorted(all_masks))
@lru_cache(None)
def choose_plus(w):
 D=set(prep_danger(w));all0=prep_all(w);full=(1<<w)-1
 pairs={min(a^b,full^a^b) for a,b in itertools.combinations_with_replacement(all0,2)}
 pairs={m for m in pairs if 2<m.bit_count()<w-2}
 targets=tuple(sorted(D|pairs));required=[2 if x in D else 1 for x in targets]
 if not targets:return ()
 opts=[]
 for weight in range(2,min(w,8)+1,2):
  for sites in itertools.combinations(range(w),weight):
   m=sum(1<<i for i in sites)
   v=sum((((m&s).bit_count()&1)<<i) for i,s in enumerate(targets))
   if v:opts.append((m,v,weight+2))
 unmet=required[:];chosen=[]
 while any(unmet):
  bits=sum((v>0)<<i for i,v in enumerate(unmet))
  c=min(opts,key=lambda x:(-(bits&x[1]).bit_count()/x[2],x[2],x[0]))
  if not (bits&c[1]):raise ArithmeticError('not covered')
  chosen.append(c);opts.remove(c)
  for i in range(len(unmet)):unmet[i]=max(0,unmet[i]-(c[1]>>i&1))
 def cover(cs):
  return all(sum((c[1]>>i&1) for c in cs)>=r for i,r in enumerate(required))
 changed=True
 while changed:
  changed=False
  for i in range(len(chosen)):
   rest=chosen[:i]+chosen[i+1:]
   if cover(rest):chosen=rest;changed=True;break
 assert cover(chosen)
 return tuple(sorted(x[0] for x in chosen))
if __name__=='__main__':
 for w in range(2,18):
  m=choose_plus(w);print(w,len(m),sum(x.bit_count() for x in m))
