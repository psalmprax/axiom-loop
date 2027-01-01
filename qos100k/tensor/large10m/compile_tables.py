"""Compile exact finite tensor/transfer transition tables; large executor still
visits every physical gate, cut, amplitude site and measurement site.
"""
from pathlib import Path
import sys,json,hashlib,math
import numpy as np
P=Path(__file__).parent;sys.path.insert(0,str(P.parent))
from exact_mps import Tensor,ExactMPS,singleton,unary,factor,transfer,local_pairs,entangled,inner,real,sign,add,mul,conj,scale,norm_vec,ZERO,ONE
from dense_oracle import execute,convert
SQ=(0,1,0,0);F=(1,1,1,0)

def divide(x,p):
 c=mul(x,conj(p));a,b,_,_=mul(p,conj(p));den=a*a-2*b*b
 if den==0:return None
 z=mul(c,(a,-b,0,0));return tuple(t//den for t in z)if all(t%den==0 for t in z)else None

def classfactor(x):
 if x==F:return 0,0,1
 phase=((1,0,0,0),(1,0,1,0),(0,0,1,0),(-1,0,1,0),(-1,0,0,0),(-1,0,-1,0),(0,0,-1,0),(1,0,-1,0))
 for k,z in enumerate(phase):
  for m in range(k%2,120):
   if z==x:return m,k,0
   z=mul(z,SQ)
 raise ValueError(f'not a certified amplitude factor {x}')

class Compiler:
 def __init__(self):
  self.T=[];self.tmap={};assert self.tensor(singleton())==0;self.G={};self.E=[];self.emap={};assert self.env((ONE,))==0;self.R={};self.L={};self.W={};self.C={};self.V=[];self.vmap={};assert self.vec((ONE,))==0;self.A={}
 def tensor(self,t):
  key=(t.dl,t.dr,t.e,t.a.tobytes())
  if key not in self.tmap:self.tmap[key]=len(self.T);self.T.append(t)
  return self.tmap[key]
 def env(self,e):
  e=tuple(e)
  if e not in self.emap:self.emap[e]=len(self.E);self.E.append(e)
  return self.emap[e]
 def vec(self,v):
  v=tuple(v)
  if v not in self.vmap:self.vmap[v]=len(self.V);self.V.append(v)
  return self.vmap[v]
 def one(self,ids,q,op):
  idx=0 if op=='H'else 1;k=(idx,ids[q],-1,-1)
  if k not in self.G:self.G[k]=(self.tensor(unary(self.T[ids[q]],op)),-1,-1)
  ids[q]=self.G[k][0]
 def mpo(self,ids,q,n,op):
  old=ids[q:q+n];k=(op,*old,*([-1]*(3-n)))
  if k not in self.G:
   f0=['P0','I']if op==2 else ['I']*3;f1=['P1','Z']if op==2 else ['P1','P1','X-I'];new=[]
   for j,tid in enumerate(old):
    t=self.T[tid];a=factor(t.a,f0[j]);b=factor(t.a,f1[j]);assert t.dl*(2 if j else 1)<=4 and t.dr*(2 if j<n-1 else 1)<=4
    if j==0:z=np.concatenate([a,b],axis=2)
    elif j==n-1:z=np.concatenate([a,b],axis=0)
    else:
     z=np.zeros((t.dl*2,2,t.dr*2,4),dtype=np.int64);z[:t.dl,:,:t.dr]=a;z[t.dl:,:,t.dr:]=b
    z.flags.writeable=False;new.append(self.tensor(Tensor(z,t.e)))
   self.G[k]=tuple(new+[-1]*(3-n))
  ids[q:q+n]=self.G[k][:n]
 def state(self,n):
  ids=[0]*n
  for q in range(n):self.one(ids,q,'H')
  for q in range(2,n,3):self.one(ids,q,'T')
  for q in range(0,n-2,3):self.mpo(ids,q,3,3)
  for q in range(n-1):self.mpo(ids,q,2,2)
  pre=ids[:]
  for q in range(2,n,3):self.one(ids,q,'H')
  return pre,ids
 def tr(self,tid,eid,side,s):
  tab=self.R if side=='R'else self.L;k=(tid,eid)if side=='R'else(tid,eid,s)
  if k not in tab:
   if side=='R':
    v,g=transfer(self.T[tid].key,self.E[eid],side,s);tab[k]=(self.env(v),g)
   else:
    t=self.T[tid];out=[ZERO]*(t.dr*t.dr);env=self.E[eid];ps=local_pairs(t.key);it=ps[0]+ps[1]if s==-1 else ps[s]
    for li,ri,c in it:
     if env[li]!=ZERO:out[ri]=add(out[ri],mul(c,env[li]))
    v,g=norm_vec(out);assert g>0;p=next(v[i*t.dr+i]for i in range(t.dr)if v[i*t.dr+i]!=ZERO);assert p[2:]==(0,0)and sign(*p[:2])>0
    vv=[divide(x,p)for x in v]
    if None not in vv:v=tuple(vv)
    else:p=ONE
    tab[k]=(self.env(v),scale(p,g))
  return tab[k]
 def contraction(self,ids):
  n=len(ids);R=[0]*(n+1);pow2=den=0
  for q in range(n-1,-1,-1):
   R[q],g=self.tr(ids[q],R[q+1],'R',-1);assert g>0 and g&(g-1)==0;pow2+=g.bit_length()-1;den+=2*self.T[ids[q]].e
  z=self.E[R[0]][0];assert z[1:]==(0,0,0) and z[0]>0 and pow2+z[0].bit_length()-1==den and z[0]&(z[0]-1)==0
  l=0
  for q in range(n-1):
   l,g=self.tr(ids[q],l,'L',-1);assert sign(*real(g))>0;k=(l,R[q+1]);v=entangled(self.E[l],self.E[R[q+1]]);self.C[k]=int(v);assert v
  reach={0};maxreach=0
  for q,tid in enumerate(ids):
   nxt=set()
   for l in reach:
    k=(tid,l,R[q+1]);vals=[];dest=[]
    for b in (0,1):
     z,g=self.tr(tid,l,'L',b);w=real(mul(inner(self.E[z],self.E[R[q+1]]),g));assert sign(*w)>0;vals.append(w);dest.append(z);nxt.add(z)
    v=(*dest,*vals[0],*vals[1]);assert k not in self.W or self.W[k]==v;self.W[k]=v
   reach=nxt;maxreach=max(maxreach,len(reach))
  return maxreach
 def ampstep(self,tid,vid,b):
  k=(tid,vid,b)
  if k not in self.A:
   t=self.T[tid];L=self.V[vid];assert len(L)==t.dl;out=[ZERO]*t.dr
   for l,x in enumerate(L):
    for r in range(t.dr):out[r]=add(out[r],mul(x,tuple(map(int,t.a[l,b,r]))))
   v,g=norm_vec(out);assert g>0;p=next(x for x in v if x!=ZERO);vv=[divide(x,p)for x in v]
   if None not in vv:v=tuple(vv)
   else:p=ONE
   # Transfer the exact algebraic scalar product as integer powers of sqrt2,
   # zeta8, and F=1+sqrt2+i. Every extracted factor is explicitly classified.
   a,k1,f=classfactor((g,0,0,0));c,k2,h=classfactor(p);self.A[k]=(self.vec(v),a+c,(k1+k2)%8,f+h)
  return self.A[k]
 def amplitude(self,ids,mode,final):
  n=len(ids);v=m=k=f=den=0
  for q,tid in enumerate(ids):
   v,a,b,c=self.ampstep(tid,v,int(mode==1 and q<2));m+=a;k+=b;f+=c;den+=self.T[tid].e
  assert self.V[v]==(ONE,) and k%8==(5 if mode else 0)and 2*den==m+n+(2*(n//3)if final else 0)and f==(n//3 if final else 0)
 def dense_check(self,n):
  pre,ids=self.state(n);g=[['H',q]for q in range(n)]+[['T',q]for q in range(2,n,3)]+[['CCX',q,q+1,q+2]for q in range(0,n-2,3)]+[['CZ',q,q+1]for q in range(n-1)]+[['H',q]for q in range(2,n,3)];s=ExactMPS(n,max_bond=4)
  for op,*qs in g:s.apply(op,*qs)
  assert all(t.e==self.T[i].e and np.array_equal(t.a,self.T[i].a)for t,i in zip(s.s,ids))
  v,e=execute(n,g)
  for i,z in enumerate(v):assert s.amplitude([(i>>j)&1 for j in range(n)])==convert(z,e)
  return len(v)
 def write(self,path):
  with path.open('w')as f:
   def tab(name,rows):
    rows=list(rows);f.write(f'{name} {len(rows)}\n');f.write(''.join(' '.join(map(str,row))+'\n'for row in rows))
   tab('T',[(t.dl,t.dr,t.e)for t in self.T]);tab('G',[(*k,*v)for k,v in sorted(self.G.items())]);tab('E',[(len(e),*e[0])for e in self.E]);tab('R',[(*k,*v)for k,v in sorted(self.R.items())]);tab('L',[(*k,v[0],*v[1])for k,v in sorted(self.L.items())]);tab('W',[(*k,*v)for k,v in sorted(self.W.items())]);tab('C',[(*k,v)for k,v in sorted(self.C.items())]);tab('A',[(*k,*v)for k,v in sorted(self.A.items())]);tab('V',[(len(v),int(v==(ONE,)))for v in self.V])

def run():
 c=Compiler();check=sum(c.dense_check(n)for n in (4,10));allreach=[]
 for n in (4,10,16,22,100,1000):
  pre,ids=c.state(n);allreach.append(c.contraction(ids));c.amplitude(pre,0,False);c.amplitude(pre,1,False);c.amplitude(ids,0,True)
 c.write(P/'tables.txt');bank=dict(tensors=[dict(dl=t.dl,dr=t.dr,e=t.e,entries=t.a.tolist())for t in c.T],environments=c.E,amp_vectors=c.V);(P/'template-bank.json').write_text(json.dumps(bank,sort_keys=True,separators=(',',':'))+'\n');out=dict(passed=True,small_dense_amplitudes=check,template_count=len(c.T),gate_transitions=len(c.G),environment_count=len(c.E),right_transitions=len(c.R),left_transitions=len(c.L),weight_transitions=len(c.W),cut_transitions=len(c.C),amplitude_transitions=len(c.A),amp_vector_count=len(c.V),max_reachable_measurement_environments=max(allreach),generated_representative_lengths=[4,10,16,22,100,1000],tables_sha256=hashlib.sha256((P/'tables.txt').read_bytes()).hexdigest(),template_bank_sha256=hashlib.sha256((P/'template-bank.json').read_bytes()).hexdigest(),scope='Exact local MPO tensor and transfer templates generated with integer dyadic arithmetic; large executor must look up each physical operation and refuse any missing transition.')
 (P/'tables-receipt.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');print(out)
if __name__=='__main__':run()
