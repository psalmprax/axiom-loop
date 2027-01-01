"""Exact bounded-bond quantum MPS; local integer tensors in Z[sqrt(2),i]/2^e.
No floating truncation, no numerical SVD, no clean-ancilla assumptions. Refuse before mutation.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import hashlib,math,random,time
import numpy as np

class ResourceRefusal(ValueError): pass
R=tuple[int,int,int,int]
ZERO=(0,0,0,0);ONE=(1,0,0,0)
# Transfer arithmetic remains exact; bound normalized coefficient and local
# sparse-pair growth to refuse adversarial contraction complexity.
TRANSFER_COEFFICIENT_BITS=256
MAX_LOCAL_PAIR_TERMS=65536
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def neg(a):return tuple(-x for x in a)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scale(a,k):return tuple(k*x for x in a)
def conj(a):return (a[0],a[1],-a[2],-a[3])
def mul(a,b):
 if a==ZERO or b==ZERO:return ZERO
 if a==ONE:return b
 if b==ONE:return a
 if a[1:]==(0,0,0):return scale(b,a[0])
 if b[1:]==(0,0,0):return scale(a,b[0])
 A,B,C,D=a;E,F,G,H=b
 return (A*E+2*B*F-C*G-2*D*H,A*F+B*E-C*H-D*G,A*G+2*B*H+C*E+2*D*F,A*H+B*G+C*F+D*E)
def sign(a,b):
 if not a:return (b>0)-(b<0)
 if not b:return (a>0)-(a<0)
 if (a>0)==(b>0):return (a>0)-(a<0)
 if a*a>2*b*b:return (a>0)-(a<0)
 return (b>0)-(b<0)
def real(r):
 assert r[2:]==(0,0),r
 return r[:2]
def positive(r):return sign(*real(r))>0
def choose(w0,w1,rng,max_bits=4096):
 a,b=real(w0);c,d=real(add(w0,w1));assert sign(a,b)>=0 and sign(c-a,d-b)>=0 and sign(c,d)>0
 if not sign(a,b):return 1,0
 if not sign(c-a,d-b):return 0,0
 u=0
 for k in range(1,max_bits+1):
  u=(u<<1)|rng.getrandbits(1);den=1<<k
  # threshold=w0/total; exact interval comparison, no approximate float.
  if sign(a*den-c*(u+1),b*den-d*(u+1))>=0:return 0,k
  if sign(a*den-c*u,b*den-d*u)<=0:return 1,k
 raise ResourceRefusal('algebraic random comparison exceeded bit budget')

def norm_vec(v):
 g=0
 for t in v:
  for x in t:g=math.gcd(g,abs(x))
 out=tuple(v)if g<=1 else tuple(tuple(x//g for x in t)for t in v)
 if any(abs(x).bit_length()>TRANSFER_COEFFICIENT_BITS for t in out for x in t):raise ResourceRefusal('normalized transfer coefficient cap')
 return out,g

def mul_sqrt2(a):
 z=np.empty_like(a);z[...,0]=2*a[...,1];z[...,1]=a[...,0];z[...,2]=2*a[...,3];z[...,3]=a[...,2];return z

def mul_i(a):
 z=np.empty_like(a);z[...,0]=-a[...,2];z[...,1]=-a[...,3];z[...,2]=a[...,0];z[...,3]=a[...,1];return z

@dataclass(frozen=True,slots=True)
class Tensor:
 a:np.ndarray
 e:int
 @property
 def dl(self):return self.a.shape[0]
 @property
 def dr(self):return self.a.shape[2]
 @property
 def key(self):return (self.dl,self.dr,self.a.tobytes())

def singleton(bit=0):
 a=np.zeros((1,2,1,4),dtype=np.int64);a[0,bit,0,0]=1;a.flags.writeable=False;return Tensor(a,0)

def safely(t,mult=1):
 # Existing data always in signed int64. Bound without abs(INT64_MIN).
 if int(t.a.max(initial=0))> (1<<59)//mult or int(t.a.min(initial=0))<-(1<<59)//mult:raise ResourceRefusal('local exact integer coefficient cap')

def unary(t,op):
 safely(t,4);a=t.a;z=a.copy();e=t.e
 if op=='X':z=z[:,::-1,:,:].copy()
 elif op=='Y':z[:,0,:,:]=-mul_i(a[:,1,:,:]);z[:,1,:,:]=mul_i(a[:,0,:,:])
 elif op=='Z':z[:,1,:,:]*=-1
 elif op=='S':z[:,1,:,:]=mul_i(a[:,1,:,:])
 elif op=='SDG':z[:,1,:,:]=-mul_i(a[:,1,:,:])
 elif op=='H':z[:,0,:,:]=mul_sqrt2(a[:,0,:,:]+a[:,1,:,:]);z[:,1,:,:]=mul_sqrt2(a[:,0,:,:]-a[:,1,:,:]);e+=1
 elif op in ('T','TDG'):
  z[:,0,:,:]=2*a[:,0,:,:];v=mul_sqrt2(a[:,1,:,:]);z[:,1,:,:]=v+(mul_i(v) if op=='T' else -mul_i(v));e+=1
 else:raise ResourceRefusal('unsupported unary operation '+op)
 z.flags.writeable=False;return Tensor(z,e)

def factor(a,op):
 if op=='I':return a
 if op=='P0':z=a.copy();z[:,1,:,:]=0;return z
 if op=='P1':z=a.copy();z[:,0,:,:]=0;return z
 if op=='X':return a[:,::-1,:,:]
 if op=='Z':z=a.copy();z[:,1,:,:]*=-1;return z
 if op=='X-I':return a[:,::-1,:,:]-a
 if op=='Z-I':z=a.copy();z[:,0,:,:]=0;z[:,1,:,:]*=-2;return z
 raise ValueError(op)

@lru_cache(maxsize=256)
def local_pairs(key):
 dl,dr,raw=key;a=np.frombuffer(raw,dtype=np.int64).reshape(dl,2,dr,4);out=[]
 for s in (0,1):
  terms=[(l,r,tuple(map(int,a[l,s,r])))for l in range(dl)for r in range(dr)if np.any(a[l,s,r])];rows=[]
  if len(terms)**2>MAX_LOCAL_PAIR_TERMS:raise ResourceRefusal('sparse local transfer pair cap')
  for l,r,x in terms:
   for m,n,y in terms:
    c=mul(x,conj(y));assert c!=ZERO;rows.append((l*dl+m,r*dr+n,c))
  out.append(tuple(rows))
 return tuple(out)

@lru_cache(maxsize=2048)
def transfer(key,env,side,s):
 dl,dr,_=key;assert len(env)==(dr*dr if side=='R'else dl*dl);out=[ZERO]*(dl*dl if side=='R'else dr*dr)
 pairs=local_pairs(key);its=pairs[0]+pairs[1]if s==-1 else pairs[s]
 for li,ri,c in its:
  i,j=(li,ri)if side=='R'else(ri,li)
  if env[j]!=ZERO:out[i]=add(out[i],mul(c,env[j]))
 return norm_vec(out)

def inner(a,b):
 assert len(a)==len(b);z=ZERO
 for x,y in zip(a,b):
  if x!=ZERO and y!=ZERO:z=add(z,mul(x,y))
 return z

@lru_cache(maxsize=1024)
def entangled(left,right):
 d=math.isqrt(len(left));assert len(right)==d*d
 if d<=1:return False
 # Product of the two Gram matrices (one transposed) has rank equal to
 # Schmidt rank. A nonzero 2x2 minor is an exact rank>=2 witness.
 mat=[[ZERO]*d for _ in range(d)]
 for i in range(d):
  for j in range(d):mat[i][j]=inner(left[i*d:(i+1)*d],right[j*d:(j+1)*d])
 for i in range(d):
  for j in range(i+1,d):
   for k in range(d):
    for l in range(k+1,d):
     if sub(mul(mat[i][k],mat[j][l]),mul(mat[i][l],mat[j][k]))!=ZERO:return True
 return False

class ExactMPS:
 """Mutable exact tensor ray. Measurements retain an unnormalized ray; probabilities normalize exactly.
 max_bytes is logical tensor plus conservative per-site transfer environment cap.
 """
 def __init__(self,n,max_bond=8,max_bytes=512*1024**2):
  if type(n)is not int or n<1 or type(max_bond)is not int or max_bond<1:raise ResourceRefusal('bad size cap')
  self.n=n;self.max_bond=max_bond;self.max_bytes=max_bytes;self.gates=0;self.mpo_span_sites=0;self.max_bond_seen=1;self.measurements=0
  self.logical_bytes=n*64;self.env_budget=n*192;self.peak_logical_bytes=self.logical_bytes;self.peak_estimated_bytes=self.logical_bytes+self.env_budget
  if self.peak_estimated_bytes>max_bytes:raise ResourceRefusal('initial memory cap')
  t=singleton();self.s=[t]*n
 def _wire(self,q):
  if type(q)is not int or not 0<=q<self.n:raise ResourceRefusal('wire out of range')
 def fingerprint(self):
  h=hashlib.sha256();h.update(f'{self.n}|{self.gates}|{self.measurements}'.encode())
  for t in self.s:h.update(t.e.to_bytes(8,'little'));h.update(t.dl.to_bytes(8,'little'));h.update(t.dr.to_bytes(8,'little'));h.update(t.a.tobytes())
  return h.hexdigest()
 def _factors(self,op,wires):
  # Ordered controls then target. Two-term MPO, arbitrary-span identity padding.
  if op=='CX':return ({wires[0]:'P0',wires[1]:'I'},{wires[0]:'P1',wires[1]:'X'})
  if op=='CZ':return ({wires[0]:'P0',wires[1]:'I'},{wires[0]:'P1',wires[1]:'Z'})
  if op in ('CCX','CCZ'):return ({},{wires[0]:'P1',wires[1]:'P1',wires[2]:'X-I'if op=='CCX'else'Z-I'})
  raise ResourceRefusal('unsupported MPO operation '+op)
 def _preflight(self,lo,hi,mult=2):
  delta=0;envdelta=0;maxb=0
  for q in range(lo,hi+1):
   t=self.s[q];dl=t.dl*(mult if q>lo else 1);dr=t.dr*(mult if q<hi else 1);maxb=max(maxb,dl,dr)
   if maxb>self.max_bond:raise ResourceRefusal('bond cap would be exceeded; no state mutation')
   delta+=64*(dl*dr-t.dl*t.dr);envdelta+=192*(dr*dr-t.dr*t.dr)
  # Conservative budget includes newly allocated affected tensors before commit.
  estimate=self.logical_bytes+self.env_budget+delta+envdelta+sum(self.s[q].a.nbytes for q in range(lo,hi+1))
  if estimate>self.max_bytes:raise ResourceRefusal('tensor/environment memory cap')
  return delta,envdelta,maxb,estimate
 def apply(self,op,*wires):
  op=op.upper();arity=1 if op in ('H','X','Y','Z','S','SDG','T','TDG')else 2 if op in ('CX','CZ','SWAP')else 3 if op in ('CCX','CCZ')else 0
  if len(wires)!=arity or not arity or len(set(wires))!=arity:raise ResourceRefusal('unsupported operation/arity')
  for q in wires:self._wire(q)
  if arity==1:
   q=wires[0];t=self.s[q];new=unary(t,op);self.s[q]=new;self.gates+=1;return
  if op=='SWAP':
   # Atomic composite: three controlled-NOTs each multiply the span bond by 2.
   lo,hi=min(wires),max(wires);self._preflight(lo,hi,8);old=self.s[lo:hi+1];meta=(self.logical_bytes,self.env_budget,self.max_bond_seen,self.peak_logical_bytes,self.peak_estimated_bytes,self.gates,self.mpo_span_sites)
   try:self.apply('CX',*wires);self.apply('CX',*reversed(wires));self.apply('CX',*wires)
   except ResourceRefusal:
    self.s[lo:hi+1]=old;(self.logical_bytes,self.env_budget,self.max_bond_seen,self.peak_logical_bytes,self.peak_estimated_bytes,self.gates,self.mpo_span_sites)=meta;raise
   self.gates-=2;return
  lo,hi=min(wires),max(wires);d,de,b,estimate=self._preflight(lo,hi);f0,f1=self._factors(op,wires);new=[]
  for q in range(lo,hi+1):
   t=self.s[q];safely(t,2);a=factor(t.a,f0.get(q,'I'));b1=factor(t.a,f1.get(q,'I'))
   if q==lo:z=np.concatenate([a,b1],axis=2)
   elif q==hi:z=np.concatenate([a,b1],axis=0)
   else:
    z=np.zeros((t.dl*2,2,t.dr*2,4),dtype=np.int64);z[:t.dl,:,:t.dr]=a;z[t.dl:,:,t.dr:]=b1
   z.flags.writeable=False;new.append(Tensor(z,t.e))
  self.s[lo:hi+1]=new;self.logical_bytes+=d;self.env_budget+=de;self.max_bond_seen=max(self.max_bond_seen,b);self.peak_logical_bytes=max(self.peak_logical_bytes,self.logical_bytes);self.peak_estimated_bytes=max(self.peak_estimated_bytes,estimate);self.gates+=1;self.mpo_span_sites+=hi-lo+1
 def right_envs(self):
  out=[None]*(self.n+1);out[-1]=(ONE,);pow2=0;scale_num=1;den=0
  for q in range(self.n-1,-1,-1):
   t=self.s[q];v,g=transfer(t.key,out[q+1],'R',-1);out[q]=v;den+=2*t.e
   if not g:return out,(ZERO,0,0)
   k=(g&-g).bit_length()-1;pow2+=k;scale_num*=g>>k
  z=out[0][0];return out,(scale(z,scale_num),pow2,den)
 def norm_is_one(self):
  R,(z,p,d)=self.right_envs();return z[1:]==(0,0,0) and z[0]>0 and ((z[0]<<(p-d))==1 if p>=d else z[0]==1<<(d-p))
 def count_entangled_cuts(self):
  R,_=self.right_envs();L=(ONE,);count=0
  for q in range(self.n-1):
   L,g=transfer(self.s[q].key,L,'L',-1);assert g>0;count+=entangled(L,R[q+1])
  return count
 def amplitude(self,bits):
  if len(bits)!=self.n:raise ValueError('bitstring length')
  L=(ONE,);pow2=0;scale_num=1;den=0
  for t,b in zip(self.s,bits):
   b=int(b);assert b in(0,1);out=[ZERO]*t.dr
   for l,x in enumerate(L):
    if x==ZERO:continue
    for r in range(t.dr):
     c=tuple(map(int,t.a[l,b,r]));out[r]=add(out[r],mul(x,c))
   L,g=norm_vec(out);den+=t.e
   if not g:return (ZERO,0)
   k=(g&-g).bit_length()-1;pow2+=k;scale_num*=g>>k
  z=scale(L[0],scale_num);e=den-pow2
  if e<0:z=scale(z,1<<-e);e=0
  while e and all(x%2==0 for x in z):z=tuple(x//2 for x in z);e-=1
  return z,e
 def _weights(self,q,L,R):
  vals=[];ls=[]
  for s in (0,1):
   v,g=transfer(self.s[q].key,L,'L',s);ls.append(v);vals.append(scale(inner(v,R[q+1]),g))
  assert all(sign(*real(v))>=0 for v in vals)and positive(add(*vals))
  return vals,ls
 def sample_z(self,shots=1,seed=0,measure=None,return_metrics=False):
  if type(shots)is not int or shots<1:raise ResourceRefusal('shots')
  if measure is None:measure=list(range(self.n))
  if len(set(measure))!=len(measure):raise ResourceRefusal('duplicate measurement wire')
  for q in measure:self._wire(q)
  if self.logical_bytes+self.env_budget+shots*len(measure)>self.max_bytes:raise ResourceRefusal('measurement memory cap')
  R,_=self.right_envs();rng=random.Random(seed);out=[];bits_used=0;nonuniform=0;deterministic=0
  for _ in range(shots):
   L=(ONE,);full=bytearray(self.n)
   for q in range(self.n):
    w,ls=self._weights(q,L,R);nonuniform+=w[0]!=w[1];b,k=choose(*w,rng);bits_used+=k;deterministic+=k==0;full[q]=b;L=ls[b]
   out.append(bytes(full[q]for q in measure))
  metrics=dict(random_bits=bits_used,conditional_nonuniform=nonuniform,conditional_deterministic=deterministic,conditional_probabilities=shots*self.n)
  return (out,metrics)if return_metrics else out
 def measure_z(self,q,seed=0):
  self._wire(q);R,_=self.right_envs();L=(ONE,)
  for j in range(q):L,g=transfer(self.s[j].key,L,'L',-1);assert g>0
  w,_=self._weights(q,L,R);b,k=choose(*w,random.Random(seed));t=self.s[q];z=t.a.copy();z[:,1-b,:,:]=0;z.flags.writeable=False;self.s[q]=Tensor(z,t.e);self.measurements+=1
  return dict(bit=b,probability_numerator=list(real(w[b])),probability_denominator=list(real(add(*w))),random_bits=k)
 def metrics(self):
  return dict(qubits=self.n,gates=self.gates,max_bond=self.max_bond_seen,logical_tensor_bytes=self.logical_bytes,peak_logical_tensor_bytes=self.peak_logical_bytes,estimated_environment_payload_bytes=self.env_budget,transfer_coefficient_bits_cap=TRANSFER_COEFFICIENT_BITS,local_pair_cap=MAX_LOCAL_PAIR_TERMS,resource_budget_scope="logical tensor storage plus estimated transfer payload, not a process hard quota",peak_estimated_bytes=self.peak_estimated_bytes,mpo_span_sites=self.mpo_span_sites,measurements=self.measurements,transfer_cache_hits=transfer.cache_info().hits,transfer_cache_misses=transfer.cache_info().misses)
