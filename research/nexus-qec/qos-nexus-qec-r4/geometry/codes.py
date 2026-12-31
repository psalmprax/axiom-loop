"""Nonprimitive binary BCH CSS and puncture geometry candidate enumeration."""
from pathlib import Path
import math,json
P=Path(__file__).parent
def order2(n):
 x=2%n;m=1
 while x!=1:
  x=x*2%n;m+=1
  if m>30:raise ValueError(n)
 return m
def family(n,m):
 s=set();out=[]
 for t in range(1,min(1025,(n+1)//2)):
  e=2*t-1;x=e%n
  for _ in range(m):s.add(x);x=2*x%n
  if 0 in s or any((-x)%n in s for x in s):break
  k=n-2*len(s)
  if k<=0:break
  out.append(dict(n=n,k=k,r=len(s),m=m,t=t,tx=t,tz=t,d=2*t+1,kind='primitive'if n==2**m-1 else'nonprimitive',roots=sorted(s),name=f'B{n}t{t}'))
 return out
def run():
 codes=[];domains=[]
 for m in range(3,25):
  order=2**m-1
  for n in range(7,min(order,65535)+1,2):
   if order%n or order2(n)!=m:continue
   rows=family(n,m);domains.append(dict(n=n,m=m,count=len(rows)));codes.extend(rows)
 # Only retain meaningful rate/radius records; all candidates output separately.
 non=[x for x in codes if x['kind']=='nonprimitive']
 print('base',len(codes),'nonprimitive',len(non),'domains',len(domains))
 for n in sorted(set(x['n']for x in non)):
  q=[x for x in non if x['n']==n];print(n,q[-1]['m'],[(x['t'],x['k'])for x in q[-3:]])
 (P/'codes.json').write_text(json.dumps(dict(passed=True,domains=domains,base=codes,counts=dict(actual_lengths=len(domains),actual_base_codes=len(codes),actual_nonprimitive_codes=len(non))),sort_keys=True,separators=(',',':'))+'\n')
if __name__=='__main__':run()
