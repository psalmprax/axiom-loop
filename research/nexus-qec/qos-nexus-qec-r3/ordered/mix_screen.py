"""Exploratory integer packing of pure ordered catalog profiles (not global proof)."""
import math,time
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from search_float import catalog,tail
N=10_000_000;CAP=87826203;TARGET=1e-13;codes=catalog();p=(1-.998**14)/2;states={(1,1):(p,())};good=[];d=0
while states:
 d+=1;out={}
 for (n,k),(q,s)in states.items():
  for a,b,t,m in codes:
   nn=n*a;kk=k*b;c=2*nn-kk
   if c>CAP:continue
   v=tail(q,a,t);key=(nn,kk)
   if key not in out or v<out[key][0]:out[key]=(v,s+((a,b,t,m),))
 for (n,k),(q,s)in out.items():
  if q<=TARGET/2:good.append((2*n-k,k,q,n,s))
 states=out
# Dominance: some codes have <=cost, >=capacity, <=error. Float screening
# only; any resulting candidate is independently fixed-point verified.
front=[]
for r in sorted(good,key=lambda r:(r[0],-r[1],r[2])):
 if any(a[1]>=r[1]and a[2]<=r[2]for a in front):continue
 front.append(r)
print('catalog tiles',len(good),'dominance frontier',len(front),flush=True)
c=np.array([r[0]/1e6 for r in front]);cap=np.array([r[1]/N for r in front]);q=np.array([r[2]*2/TARGET for r in front]);bounds=Bounds(np.zeros(len(c)),np.array([min(CAP//r[0],(N+r[1]-1)//r[1])for r in front]));cons=LinearConstraint(np.vstack([cap,q,c]),[1,0,0],[np.inf,1,CAP/1e6])
x=milp(c,integrality=np.ones(len(c)),bounds=bounds,constraints=cons,options={'time_limit':10,'mip_rel_gap':0})
print('solver',x.status,x.message,'fun',x.fun,flush=True)
if x.x is not None:
 a=[(int(round(v)),front[i])for i,v in enumerate(x.x)if v>.5]
 print(a,flush=True);print('cost',sum(z*r[0]for z,r in a),'capacity',sum(z*r[1]for z,r in a),'joint',sum(z*r[2]*2 for z,r in a),flush=True)
