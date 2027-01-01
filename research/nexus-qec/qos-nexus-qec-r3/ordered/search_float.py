import math,time
N=10_000_000;CAP=88489917;TARGET=1e-13
def catalog():
 out=[]
 for m in range(3,10):
  n=2**m-1;S=set()
  for t in range(1,100):
   for e in (2*t-1,2*t):
    x=e%n
    for _ in range(m):S.add(x);x=2*x%n
   if S&{(-s)%n for s in S}:break
   k=n-2*len(S)
   if k<=0:break
   out.append((n,k,t,m))
 return out
def tail(p,n,t):
 if p<=0:return 0.
 if p>=1:return 1.
 # stable positive tail for small p
 if p>=.25:
  # Enough for candidate screening; complement safe here.
  return max(0.,1-sum(math.comb(n,i)*p**i*(1-p)**(n-i)for i in range(t+1)))
 a=math.comb(n,t+1)*p**(t+1)*(1-p)**(n-t-1)
 s=a
 for i in range(t+2,n+1):
  a*=((n-i+1)/i)*(p/(1-p));s+=a
  if a<=max(1e-300,s*1e-17)and i>n*p:break
 return min(1.,s)
def main():
 cs=catalog();p=(1-.998**14)/2;states={(1,1):(p,())};good=[];t0=time.time();depth=0
 while states:
  depth+=1;out={};trans=0;pruned=0
  for (n,k),(q,s)in states.items():
   for a,b,t,m in cs:
    nn=n*a;kk=k*b;c=2*nn-kk
    if c>CAP or N*c>CAP*kk:pruned+=1;continue
    trans+=1;v=tail(q,a,t);key=(nn,kk)
    if key not in out or v<out[key][0]:out[key]=(v,s+((a,b,t,m),))
  for (n,k),(q,s)in out.items():
   tiles=(N+k-1)//k;phys=tiles*(2*n-k)
   if phys<=CAP:
    good.append((q*2*N,phys,tiles,k,n,s,q*2*tiles*k))
  print(depth,len(out),trans,pruned,'elapsed',time.time()-t0,flush=True)
  states=out
 print('best error',sorted(good)[:15]);print('target best',sorted((x for x in good if x[0]<=TARGET),key=lambda x:x[1])[:15])
if __name__=='__main__':main()
