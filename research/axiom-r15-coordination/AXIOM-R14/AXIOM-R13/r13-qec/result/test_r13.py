import unittest,random
from observed_phase import *
from parallel_chart import *
class R13(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.c=data();cls.L=json.loads((HERE/'parallel-schedule.json').read_text());cls.ph,cls.rs=signatures(cls.L,cls.c)
  cls.extra={int(s):tuple(map(int,v)) for s,v in json.loads((HERE/'parallel-decoder.json').read_text()).items()}
  cls.map=dict(cls.c.corrections)|cls.extra
 def test_ideal_complete_logical_layer(self):
  d={r['logical_mask']:r['exponent'] for r in read('results.json')['targets']}
  self.assertEqual(sorted(self.ph),sorted(d.items()))
  gates=[v for l in self.L for v in l]
  for t in range(4096):
   w=xorrows(t,self.c.lx);e=0
   for op,a,b in gates:
    if op=='CX':w^=((w>>a)&1)<<b
    else:e=(e+b*((w>>a)&1))%8
   self.assertEqual(w,xorrows(t,self.c.lx));self.assertEqual(e,sum(a*tp.parity(t,m) for m,a in d.items())%8)
 def test_ideal_affine_stabilizer_controls(self):
  rng=random.Random(137)
  for _ in range(128):
   t=rng.randrange(4096);v=xorrows(t,self.c.lx)^xorrows(rng.randrange(1<<20),self.c.sx)
   # Inject identity after final layer directly.
   r=((len(self.L)-1,'idle',0),0,0,0,0)
   self.assertEqual(independent_apply(self.L,r,v,(0,0)),(v,sum(a*tp.parity(t,m) for m,a in self.ph)%8))
 def test_decoder_lock_and_exact_census(self):
  self.assertFalse(set(self.extra)&set(self.c.corrections))
  for s,p in self.extra.items():self.assertEqual(self.c.label(*p)&SYN,s)
  corr,counts,cache=fit(self.rs,self.ph,self.c)
  self.assertEqual(corr,self.map)
  old=classify(self.rs,self.ph,self.c,self.c.corrections,cache);new=classify(self.rs,self.ph,self.c,self.map,cache)
  self.assertLess(new['single_fault_equivalent_failure_locations'],old['single_fault_equivalent_failure_locations'])
  self.assertEqual(sum(new['events'].values()),len(self.rs))
 def test_78_invisible_phase_faults(self):
  cache={};invisible=[]
  for r in self.rs:
   if r[0][1]=='P8' and r[1]==2:
    s,lab,p=effective(r,self.c,self.ph,cache)
    self.assertEqual(s,0);self.assertIsNotNone(lab);self.assertNotEqual(lab,0)
    invisible.append(r)
  self.assertEqual(len(invisible),78)
  # Actual adaptive observed syndrome for one independently chosen witness.
  r=invisible[17];B=blocks(self.c)
  clean=tp.run(self.c,B,(0,0),{});fault=tp.run(self.c,B,r[2:4],{})
  self.assertEqual(clean['history'],fault['history']);self.assertEqual(clean['correction'],fault['correction'])
 def test_independent_trajectory_classification(self):
  out=check_direct(self.L,self.rs,self.ph,self.c,self.map,202701151)
  self.assertGreater(sum(out.values()),100);self.assertEqual(set(out),{'P8','CX','idle'})
 def test_bipartite_optimal_matching(self):
  terms=read('results.json')['targets'];masks=[int(next(r['mask'] for r in terms if r['logical_mask']==1<<i)) for i in range(12)]
  rng=random.Random(18);piv=[rng.choice(v) for v in private(masks)];L=bank_layers(masks,piv,rng)
  edges=[(q,piv[i]) for i,m in enumerate(masks) for q in bits(m^(1<<piv[i]))]
  self.assertEqual(Counter((a,b) for l in L for k,a,b in l),Counter(edges))
  deg=Counter(q for e in edges for q in e)
  self.assertEqual(len(L),max(deg.values()))
  for l in L:self.assertEqual(len(set(q for _,a,b in l for q in (a,b))),2*len(l))

 def test_conservative_decoder_admits_only_unique_classes(self):
  from conservative_decoder import fit_safe
  corr,counts,cache,classes=fit_safe(self.rs,self.ph,self.c)
  saved={int(s):tuple(map(int,v)) for s,v in json.loads((HERE/'parallel-safe-decoder.json').read_text()).items()}
  self.assertEqual(corr,dict(self.c.corrections)|saved)
  self.assertEqual(len(saved),126)
  for r in self.rs:
   s,lab,p=effective(r,self.c,self.ph,cache)
   if s in saved:self.assertEqual(lab,self.c.label(*saved[s]))

if __name__=='__main__':unittest.main()
