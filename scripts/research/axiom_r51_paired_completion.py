"""Exact rank-one completion and bounded basis exchange for joint GF4096 products.
The target is (a*b, a*b^2). Each admitted tensor is checked on all 144 basis
pairs. Span completion uses an exact 12-bit kernel for each nonzero left
form; no random lane fingerprint can certify an algebraic identity.
"""
from pathlib import Path
import argparse,json,random,time
from axiom_r51_rank_escape import mul,solve_basis,reduce_coord

def outer(a,b):
 return sum(b<<(12*i) for i in range(12) if a>>i&1)
def target():
 t=[0]*24
 for i in range(12):
  for j in range(12):
   x=mul(1<<i,1<<j)|(mul(1<<i,mul(1<<j,1<<j))<<12)
   while x:
    h=(x&-x).bit_length()-1;x^=1<<h;t[h]|=1<<(12*i+j)
 return t

def verify(ts):
 for i in range(12):
  for j in range(12):
   x=0
   for a,b,w in ts:
    if a>>i&1 and b>>j&1:x^=w
   if x!=mul(1<<i,1<<j)|(mul(1<<i,mul(1<<j,1<<j))<<12):return False
 return True

def complete(fs):
 b=solve_basis([outer(a,b)for a,b in fs]);cols=[[reduce_coord(1<<(12*i+j),b)[0]for j in range(12)]for i in range(12)];v=[0]*12;prev=0;found=[]
 for st in range(1,4096):
  a=st^(st>>1);ix=(a^prev).bit_length()-1;v=[x^y for x,y in zip(v,cols[ix])];prev=a;kern=[0];E={}
  for j,x in enumerate(v):
   c=1<<j
   while x:
    k=x.bit_length()-1
    if k not in E:E[k]=(x,c);break
    z,w=E[k];x^=z;c^=w
   if not x:kern.extend(z^c for z in kern[:])
  found.extend((a,k)for k in kern[1:])
 return found,len(b)

def construct(fs,T):
 b=solve_basis([outer(a,b)for a,b in fs]);weights=[0]*len(fs)
 for j,t in enumerate(T):
  r,m=reduce_coord(t,b)
  if r:return None
  while m:k=(m&-m).bit_length()-1;m^=1<<k;weights[k]|=1<<j
 return [(a,b,w)for (a,b),w in zip(fs,weights)if w]

def main():
 p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('out',type=Path);p.add_argument('--rounds',type=int,default=200);p.add_argument('--trials',type=int,default=64);p.add_argument('--seed',type=int,default=51053);p.add_argument('--extra',type=int,default=1);o=p.parse_args();rng=random.Random(o.seed);t=time.monotonic();inc=[tuple(r)for r in json.loads(o.baseline.read_text())['terms']];assert verify(inc);T=target();baseline=len(inc);best=inc;current=inc;history=[];completed=0;static=None;tried=0
 for n in range(o.rounds):
  fs=[(a,b)for a,b,w in current]
  if n:
   for _ in range(o.extra):
    (a,b),(c,d)=rng.sample(fs,2);z=rng.choice([(a^c,b),(a,b^d),(c^a,d),(c,d^b),(a^c,b^d)])
    if z[0] and z[1] and z not in fs:fs.append(z)
  found,rank=complete(fs);completed+=1
  if static is None:static=dict(rank=rank,rank_one=len(found))
  winner=current;wl=len(current)
  for i in range(o.trials):
   cand=found[:];rng.shuffle(cand);tried+=1;res=construct(cand,T)
   if res and len(res)<=wl:
    winner=res;wl=len(res)
    if wl<len(best):assert verify(res);best=res;history.append(dict(round=n,rank=wl,span=rank,found=len(found)));print('improved',history[-1],flush=True)
  if wl<=len(current):current=winner
  if n%25==0:print('round',n,'rank one',len(found),'best',len(best),flush=True)
 assert verify(best);r=dict(baseline_rank=baseline,baseline_completion=static,rounds=completed,basis_trials=tried,seed=o.seed,extra=o.extra,best_rank=len(best),history=history,terms=best,exact_144_basis=True,seconds=time.monotonic()-t,scope='asymmetric rank-one span extensions, randomized support search')
 o.out.write_text(json.dumps(r,indent=2)+'\n');print({k:v for k,v in r.items()if k!='terms'})
if __name__=='__main__':main()
