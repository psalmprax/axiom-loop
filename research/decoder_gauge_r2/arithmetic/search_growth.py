import json,sys,itertools
ALL=(1<<64)-1
class B:
 def __init__(self,vs=()):self.v={};[self.add(x)for x in vs]
 def red(self,x,m=0):
  for p,(y,z)in sorted(self.v.items(),reverse=True):
   if x>>p&1:x^=y;m^=z
  return x,m
 def add(self,x,m=0):
  x,m=self.red(x,m)
  if x:
   p=x.bit_length()-1;self.v[p]=(x,m)
   for k,(y,z)in list(self.v.items()):
    if k!=p and y>>p&1:self.v[k]=(y^x,z^m)
   return True
  return False
 def __len__(self):return len(self.v)
 def basis(self):return [self.v[k][0]for k in sorted(self.v)]
def comb(v,m):return __import__('functools').reduce(int.__xor__,(x for i,x in enumerate(v)if m>>i&1),0)
probes=0;states=0

def solve(S,E,visited):
 global probes,states
 if len(S)==len(E):return []
 key=tuple(S.basis())
 if key in visited:return None
 visited.add(key);states+=1
 J=B([ALL]);base=[]
 for x in S.basis():
  if J.add(x):base.append(x)
 Q=B(S.basis());qs=[]
 for x in E.basis():
  if Q.add(x):qs.append(x)
 targets={S.red(comb(qs,m))[0]for m in range(1,1<<len(qs))}
 found={}
 for a in range(1,1<<len(base)):
  x=comb(base,a);R=B()
  for i,q in enumerate(base):R.add(S.red(x&q)[0],1<<i)
  probes+=1
  for t in targets-found.keys():
   rr,b=R.red(t)
   if rr:continue
   y=comb(base,b);z=x&y;assert S.red(z)[0]==t
   found[t]=(x,y)
  if len(found)==len(targets):break
 for t,(x,y)in found.items():
  P=B(S.basis());P.add(x&y);sub=solve(P,E,visited)
  if sub is not None:return [(x,y),*sub]
 return None
r=json.load(open(sys.argv[1]));hits=[]
for row in r['rows']:
 d1,d2=row['codim']
 if d1 or not 1<d2<row['CCX']:continue
 S=B([ALL,*row['source_state'].values()]);E=B([ALL,*row['target_state'].values()]);p0=probes;s0=states
 print('testing',row['start'],row['end'],row['CCX'],d2,flush=True)
 plan=solve(S,E,set())
 print('result',plan,'probes',probes-p0,'states',states-s0,flush=True)
 if plan is not None:hits.append(dict(row,plan=plan));break
json.dump({'hits':hits,'probes':probes,'states':states},open(sys.argv[2],'w'),indent=2)
