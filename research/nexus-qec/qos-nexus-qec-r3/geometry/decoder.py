"""Actual syndrome BCH decoder and two-erasure fill decoder for punctured endpoint."""
from pathlib import Path
import sys,json,random,time
P=Path(__file__).parent;R=P.parents[1];sys.path.insert(0,str(R/'qos-nexus-qec/rate-bound'))
from bch_codes import null_basis
def support(v):
 while v:
  p=(v&-v).bit_length()-1;yield p;v^=1<<p
def sig(v,H):return sum(((v&h).bit_count()&1)<<i for i,h in enumerate(H))
class BCH:
 def __init__(self,c):
  self.n=c['n'];self.t=c['t'];self.exp=c['alpha_powers'];self.log=[-1]*(self.n+1)
  for i,v in enumerate(self.exp):self.log[v]=i
  self.H=c['H']
 def mul(self,a,b):return 0 if not a or not b else self.exp[(self.log[a]+self.log[b])%self.n]
 def div(self,a,b):
  if not b:raise ZeroDivisionError()
  return 0 if not a else self.exp[(self.log[a]-self.log[b])%self.n]
 def synd(self,word):
  pos=list(support(word));return [self._sum_exp(pos,e)for e in range(1,2*self.t+1)]
 def _sum_exp(self,pos,e):
  v=0
  for j in pos:v^=self.exp[e*j%self.n]
  return v
 def correct(self,word):
  if not sig(word,self.H):return word
  s=self.synd(word);N=len(s);C=[1]+[0]*N;B=[1]+[0]*N;L=0;m=1;b=1
  for n in range(N):
   d=s[n]
   for i in range(1,L+1):d^=self.mul(C[i],s[n-i])
   if not d:m+=1;continue
   T=C.copy();coef=self.div(d,b)
   for j in range(N+1-m):C[j+m]^=self.mul(coef,B[j])
   if 2*L<=n:L=n+1-L;B=T;b=d;m=1
   else:m+=1
  if L>self.t or L<=0:return None
  mask=0
  for j in range(self.n):
   v=C[L];x=self.exp[-j%self.n]
   for i in range(L-1,-1,-1):v=self.mul(v,x)^C[i]
   if not v:mask|=1<<j
  if mask.bit_count()!=L:return None
  result=word^mask
  return result if not sig(result,self.H) else None
class Punctured:
 def __init__(self,parent,code):
  self.parent=BCH(parent);self.c=code
  assert code['punctures']==[0,1] and code['t']==parent['t']-1
 def correct(self,y):
  candidates=set()
  for fill in range(4):
   z=self.parent.correct((y<<2)|fill)
   if z is None:continue
   w=z>>2
   if (w^y).bit_count()<=self.c['t'] and not sig(w,self.c['H']):candidates.add(w)
  if len(candidates)>1:raise RuntimeError('distance guarantee violated')
  return next(iter(candidates))if candidates else None
def sample_word(basis,rng):
 v=0
 for x in rng.sample(basis,min(len(basis),rng.randrange(1,25))):v^=x
 return v
def run():
 data=json.loads((P/'matrices.json').read_text());a=data['base'];b=data['parent'];c=data['punctured'];aa=BCH(a);cc=Punctured(b,c);rng=random.Random(631911)
 na=nc=lanes=0;t=time.monotonic()
 # Actual nonzero codewords and max-radius errors on both primitives.
 abasis=a['H']+a['logical_X'];pbasis=null_basis(b['H'],b['n'])
 for w in range(7):
  for trial in range(8):
   word=sample_word(abasis,rng);err=sum(1<<j for j in rng.sample(range(a['n']),w));assert aa.correct(word^err)==word;na+=1
 for w in (0,1,2,7,15,28,29):
  for trial in range(4):
   parent=sample_word(pbasis,rng);word=parent>>2;err=sum(1<<j for j in rng.sample(range(c['n']),w));assert cc.correct(word^err)==word;nc+=1
 # Max-radius bad-child event may corrupt every lane simultaneously.
 # Actual outer received classical codeword zero, error support <=29.
 bad=rng.sample(range(c['n']),29);v=sum(1<<j for j in bad)
 for lane in range(a['k']):
  e=v if lane<2 else sum(1<<j for j in bad if rng.getrandbits(1));assert cc.correct(e)==0;lanes+=1
 # Check puncture correction really uses nonzero erasure fill witness:
 parent=next(x for x in pbasis if x&3);y=parent>>2
 err=sum(1<<j for j in rng.sample(range(c['n']),29));assert cc.correct(y^err)==y
 out=dict(passed=True,actual_inner_nonzero_codeword_decoder_cases=na,actual_outer_nonzero_codeword_erasure_decoder_cases=nc+1,actual_correlated_max_bad_child_outer_lane_decodes=lanes,actual_erasure_fill_candidates_per_outer_decode=4,scope='Actual classical destructive endpoint BCH syndrome/Chien correction and two-erasure fill decoding; no full 10M quantum shots. Uniqueness from punctured d≥59; exact guarantee for errors≤29. Nonzero classical codewords tested.',seconds=round(time.monotonic()-t,6))
 (P/'decoder.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
if __name__=='__main__':run()
