"""Discover sparse cat-state verification parities from exact single-fault X support.

A cat preparation's dangerous X supports are all one-event propagation
patterns excluding weight 0,1,w-1,w; each even-parity flag mask is a linear
test. Greedily cover the complete dangerous set using low-weight tests.
No unverified safety transfer: full circuit audit repeats on new flags.
"""
from functools import lru_cache
import random,itertools,math,json
from pathlib import Path
@lru_cache(None)
def prep_danger(w):
 layers=[]
 for level in range(math.ceil(math.log2(w))):
  layers.append([(i,i+(1<<level)) for i in range(min(1<<level,w)) if i+(1<<level)<w])
 # Initial and every post-preparation-layer single data/ancilla X fault
 # plus simultaneous X on both CNOT operands at any location.
 danger=set()
 for j in range(-1,len(layers)):
  masks=[1<<i for i in range(w)]
  if j>=0:masks += [(1<<i)|(1<<k) for i,k in layers[j]]
  for x in masks:
   for layer in layers[j+1:]:
    for c,t in layer:
     if x>>c&1:x^=1<<t
   if 1<x.bit_count()<w-1:danger.add(min(x,x^((1<<w)-1)))
 return tuple(sorted(danger))
@lru_cache(None)
def choose(w):
 D=prep_danger(w)
 if not D:return ()
 full=(1<<len(D))-1
 opts=[]
 for weight in range(2,min(w,8)+1,2):
  for sites in itertools.combinations(range(w),weight):
   m=sum(1<<i for i in sites)
   v=sum((((m&s).bit_count()&1)<<i) for i,s in enumerate(D))
   if v:opts.append((m,v,weight+2))
 # Deterministic greedy with ancilla prep/readout cost.
 chosen=[];left=full
 while left:
  m,v,c=min(opts,key=lambda z:(-(left&z[1]).bit_count()/z[2],z[2],z[0]))
  if not (v&left):raise ArithmeticError('uncovered')
  chosen.append((m,v,c));left&=~v
 # Delete redundant flags. Try exact bounded pair replacements on chosen.
 changed=True
 while changed:
  changed=False
  for i in range(len(chosen)):
   rest=chosen[:i]+chosen[i+1:];cover=0
   for _,v,_ in rest:cover|=v
   if cover==full:chosen=rest;changed=True;break
  if changed:continue
  for i,j in itertools.combinations(range(len(chosen)),2):
   rest=[x for k,x in enumerate(chosen) if k not in (i,j)];cover=0
   for _,v,_ in rest:cover|=v
   missing=full^cover
   better=[x for x in opts if not (missing&~x[1]) and x[2]<chosen[i][2]+chosen[j][2]]
   if better:chosen=rest+[min(better,key=lambda x:(x[2],x[0]))];changed=True;break
 assert all(any((m&s).bit_count()&1 for m,_,_ in chosen) for s in D)
 return tuple(sorted(m for m,_,_ in chosen))
if __name__=='__main__':
 for w in range(2,18):
  D=prep_danger(w);m=choose(w);print(w,len(D),len(m),sum(x.bit_count() for x in m),m)
