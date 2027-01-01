"""Exact width-two chart for the same phase circuit; no numerical truncation."""
from pathlib import Path
import sys,json,hashlib,itertools
import numpy as np
P=Path(__file__).parent
BASE=P.parent.parent/'qos100k/tensor';sys.path[:0]=[str(BASE/'large10m'),str(BASE)]
import compile_tables as ct
from compile_tables import Compiler
from exact_mps import Tensor,ExactMPS,unary,mul,ZERO,ONE
from dense_oracle import execute,convert
SQ=(0,1,0,0)
PH=((0,1,0,0),(1,0,1,0),(0,0,0,1),(-1,0,1,0),(0,-1,0,0),(-1,0,-1,0),(0,0,0,-1),(1,0,-1,0))
old_factor=ct.classfactor
def classfactor(x):
 try:return old_factor(x)
 except ValueError:
  z=ct.F
  for m in range(10):
   if z==x:return m,0,1
   z=mul(z,SQ)
  raise
ct.classfactor=classfactor
def tensor(dl,dr,fn):
 a=np.zeros((dl,2,dr,4),dtype=np.int64)
 for l,b,r in itertools.product(range(dl),range(2),range(dr)):a[l,b,r]=fn(l,b,r)
 a.flags.writeable=False
 return Tensor(a,1)
class Rank2(Compiler):
 def state(self,n,mode='all'):
  assert n>=4 and n%6==4
  a=self.tensor(tensor(1,2,lambda l,b,r: SQ if b==r else ZERO))
  ai=self.tensor(tensor(2,2,lambda l,b,r:PH[4*l*b] if b==r else ZERO))
  b=self.tensor(tensor(2,2,lambda a,b,c:PH[((c^(a*b))+4*(a*b+b*c))%8]))
  c=self.tensor(tensor(2,2,lambda l,b,r:SQ if l==b==r else ZERO))
  tail=self.tensor(tensor(2,1,lambda l,b,r:PH[4*l*b]))
  ch=self.tensor(unary(self.T[c],'H'))
  # single H on physical n//2; n=100k => index2 mod3
  pre=[a]+[b,c]+[z for _ in range((n-4)//3)for z in (ai,b,c)]+[tail]
  post=pre[:]
  if mode=='all':
   for q in range(2,n,3):post[q]=ch
  elif mode=='single':assert n//2%3==2;post[n//2]=ch
  else:assert mode=='none'
  self.layout=(a,ai,b,c,ch,tail)
  return pre,post
 def dense_check(self,n):
  result=0
  for mode in ('none','all','single'):
   pre,ids=self.state(n,mode)
   g=[['H',q]for q in range(n)]+[['T',q]for q in range(2,n,3)]+[['CCX',q,q+1,q+2]for q in range(0,n-2,3)]+[['CZ',q,q+1]for q in range(n-1)]
   if mode=='all':g += [['H',q]for q in range(2,n,3)]
   if mode=='single':g += [['H',n//2]]
   v,e=execute(n,g);s=ExactMPS(n,max_bond=2);s.s=[self.T[i]for i in ids]
   for i,z in enumerate(v):assert s.amplitude([(i>>j)&1 for j in range(n)])==convert(z,e),(n,mode,i,s.amplitude([(i>>j)&1 for j in range(n)]),convert(z,e));result+=1
  return result
def run():
 c=Rank2();checks=sum(c.dense_check(n)for n in (4,10));reach=[]
 for n in (4,10,16,22,100,1000):
  for mode in ('none','all','single'):
   pre,ids=c.state(n,mode);reach.append(c.contraction(ids))
   c.amplitude(pre,0,False);c.amplitude(pre,1,False)
   if mode=='all':c.amplitude(ids,0,True)
 c.write(P/'tables.txt');bank=dict(tensors=[dict(dl=t.dl,dr=t.dr,e=t.e,entries=t.a.tolist())for t in c.T],environments=c.E,amp_vectors=c.V,layout=c.layout)
 (P/'template-bank.json').write_text(json.dumps(bank,sort_keys=True,separators=(',',':'))+'\n')
 (P/'layout.txt').write_text(' '.join(map(str,c.layout))+'\n')
 out=dict(passed=True,dense_amplitudes=checks,template_count=len(c.T),environment_count=len(c.E),right_transitions=len(c.R),left_transitions=len(c.L),weight_transitions=len(c.W),cut_transitions=len(c.C),amplitude_transitions=len(c.A),amp_vector_count=len(c.V),max_reachable_measurement_environments=max(reach),generated_representative_lengths=[4,10,16,22,100,1000],tables_sha256=hashlib.sha256((P/'tables.txt').read_bytes()).hexdigest(),template_bank_sha256=hashlib.sha256((P/'template-bank.json').read_bytes()).hexdigest())
 (P/'tables-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n');print(out)
if __name__=='__main__':run()
