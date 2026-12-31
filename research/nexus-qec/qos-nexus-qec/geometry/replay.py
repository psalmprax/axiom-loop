"""Actual syndrome-only base and small recursive CSS decoder/extraction tests."""
from pathlib import Path
import json,itertools,random,time,sys,math
P=Path(__file__).parent;R=P.parents[1]
sys.path.insert(0,str(R/'qos-nexus/repos/axiom-gtc/src'))
from axiom_gtc.parity_k16_css64 import parity_k16_css64
from axiom_gtc.multi_css_sector import MultiCSSDecoder
from matrices import parity,check
def sig(word,rows):return sum(parity(word,x)<<i for i,x in enumerate(rows))
def masks(n,t):
 for w in range(t+1):
  for pos in itertools.combinations(range(n),w):yield sum(1<<p for p in pos)
def xor(xs):
 v=0
 for x in xs:v^=x
 return v
class Decoder:
 def __init__(self,c,axis):
  self.c=c;self.axis=axis;self.rows=c['sz'if axis==0 else 'sx'];self.logical=c['lz'if axis==0 else 'lx'];self.ops=c['lx'if axis==0 else 'lz'];self.t=(c['distance_lower'][axis]-1)//2
  r={};a=(self.t+1)//2;b=self.t-a
  for x in masks(c['n'],a):r.setdefault(sig(x,self.rows),x)
  self.table=r;self.half=[(sig(x,self.rows),x)for x in masks(c['n'],b)]
 def correction(self,syndrome):
  for s,x in self.half:
   if syndrome^s in self.table:return x^self.table[syndrome^s]
  return None
 def logical_error(self,e):
  rep=self.correction(sig(e,self.rows))
  if rep is None:raise ValueError('unsupported syndrome')
  r=e^rep;assert sig(r,self.rows)==0
  return sig(r,self.logical)
def test(gauged=False):
 data=json.loads((P/('gauged-matrices.json'if gauged else'matrices.json')).read_text());base=data['base'];rng=random.Random(631931)
 ds={(k,a):Decoder(c,a)for k,c in base.items()for a in (0,1)}
 # Base syndrome extraction via literal ideal parity-star CNOT operations.
 # For X checks, computational conjugation by Hadamard on data and ancilla
 # reverses CNOT direction, so the same basis arithmetic applies.
 syndrome_replays=0;cnots=0;bcases=0;gcases=0;gtc_cross=0
 g=parity_k16_css64();gd=MultiCSSDecoder(g,3,3)
 for name,c in base.items():
  n=c['n']
  for axis in (0,1):
   d=ds[name,axis];rows=d.rows
   for word in [0,*[1<<i for i in range(n)],*[rng.randrange(1<<n)for _ in range(32)]]:
    state=word
    for j,row in enumerate(rows):
     for i in range(n):
      if row>>i&1:state^=((state>>i)&1)<<(n+j);cnots+=1
    assert state&((1<<n)-1)==word and state>>n==sig(word,rows);syndrome_replays+=1
   if name.startswith('H'):
    cases=list(masks(n,1))
   else:
    cases=list(masks(n,2))
    for w in range(3,d.t+1):
     cases.extend(sum(1<<i for i in rng.sample(range(n),w))for _ in range(1024))
   for e in cases:
    assert d.logical_error(e)==0;bcases+=1
    if name=='GTC-k16':
     gcases+=1
     if e.bit_count()<=3:
      sy=g.syndrome(e,0)if axis==0 else g.syndrome(0,e);rep=gd.representative(sy);assert rep is not None
      assert g.logical_masks(e^rep[0],0)==(0,0)if axis==0 else g.logical_masks(0,e^rep[1])==(0,0)
      gtc_cross+=1
 # Actual concatenated base decoders, not only abstract threshold formula.
 # Each child may suffer arbitrary correlated multi-logical lane errors.
 # Test max correctable failed-child subsets, all-lane and random lane masks.
 composed=0;lane_checks=0;controls=0
 for inner,outer in [('H5','H5'),('H3','GTC-k16'),('GTC-k16','H5')]:
  c0,c1=base[inner],base[outer]
  for axis in (0,1):
   d0,d1=ds[inner,axis],ds[outer,axis]
   for trial in range(100):
    bad=set(rng.sample(range(c1['n']),d1.t));lane_words=[0]*c0['k']
    for j in range(c1['n']):
     if j in bad:
      mask=(1<<c0['k'])-1 if trial==0 else rng.randrange(1,1<<c0['k'])
      e=xor(v for i,v in enumerate(d0.ops)if mask>>i&1)
     else:e=sum(1<<i for i in rng.sample(range(c0['n']),rng.randrange(d0.t+1)))
     y=d0.logical_error(e)
     assert y==0 if j not in bad else y==mask
     for i in range(c0['k']):lane_words[i]|=(y>>i&1)<<j
    assert all(d1.logical_error(x)==0 for x in lane_words);composed+=1;lane_checks+=len(lane_words)
   # Deliberate logical output must not be mistaken for corrected error.
   assert d1.logical_error(d1.ops[0])&1;controls+=1
 out=dict(passed=True,actual_base_correctable_cases=bcases,actual_GTC_cases=gcases,actual_GTC_decoder_crosscheck_cases=gtc_cross,actual_literal_ideal_syndrome_extraction_replays=syndrome_replays,actual_classical_CNOT_parity_updates=cnots,actual_two_layer_correlated_child_error_cases=composed,actual_outer_lane_decodes=lane_checks,deliberate_logical_failure_controls=controls,scope='Actual classical syndrome-only decoder replay for small CSS base and two-layer blocks; ideal nondemolition syndrome parity circuit truth checks only, no noisy gate or full millions-qubit shots.')
 (P/('replay-gauged.json'if gauged else'replay.json')).write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
 return out
if __name__=='__main__':test();test(True)
