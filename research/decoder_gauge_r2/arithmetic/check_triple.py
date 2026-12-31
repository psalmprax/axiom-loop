import re,sys,itertools
from pathlib import Path
lines=[x.split()for x in Path(sys.argv[1]).read_text().splitlines()];a,b=map(int,sys.argv[2:4]);ops=[]
for line in lines:
 i=int(line[0]);
 if not a<=i<b:continue
 op=int(line[2]);q=tuple(map(int,re.search(r'\[([\d, ]+)\]', ' '.join(line[3:])).group(1).split(',')));ops.append((op,q))
qs=sorted(set(itertools.chain.from_iterable(q for op,q in ops)));D=len(qs);pos={x:i for i,x in enumerate(qs)};ops=[(o,tuple(pos[x]for x in r))for o,r in ops]
def run(x,stream):
 for o,r in stream:
  if o==49:
   a,b,c=r;x^=((x>>a&1)&(x>>b&1))<<c
  elif o==33:
   a,b=r;x^=(x>>a&1)<<b
  elif o==34:
   a,b=r
   if (x>>a^x>>b)&1:x^=(1<<a)|(1<<b)
  elif o==17:x^=1<<r[0]
  else:raise ValueError(o)
 return x
def anf(y):
 y=y[:]
 for j in range(D):
  for i in range(1<<D):
   if i>>j&1:y[i]^=y[i^(1<<j)]
 return y
for name,stream in [('full',ops),('remove_first',[ops[0],*ops])]:
 vs=anf([run(x,stream)for x in range(1<<D)]);non=[(i,x)for i,x in enumerate(vs)if i.bit_count()>1 and x];print(name,'support',D,'degree',max(i.bit_count()for i,x in non),'directions',set(x for i,x in non),'count',len(non));print(non[:50]);
G=[run(x,ops)for x in range(1<<D)];V=anf(G);linear=[V[1<<i]for i in range(D)];cubic={v for i,v in enumerate(V)if i.bit_count()>2 and v};assert len(cubic)==1;v=cubic.pop();u=next(y for i,y in enumerate(V)if i.bit_count()==2 and y not in (0,v));p_terms=[i for i,y in enumerate(V)if i.bit_count()==2 and y in (u,u^v)]
pr=[0]*D
for z in p_terms:
 i,j=[i for i in range(D)if z>>i&1];pr[i]^=1<<j;pr[j]^=1<<i
pr=[x for x in set(pr)if x];assert len(pr)<=3
forms=set(pr)
def xorrows(w):
 return __import__('functools').reduce(int.__xor__,(x for i,x in enumerate(linear)if w>>i&1),0)
W=[w for w in range(1,1<<D)if all((w&x).bit_count()%2==0 for x in pr)and xorrows(w)in (u,u^v)];print('u,v',u,v,'polar factors',pr,'possible first target directions',W)
for w in W:
 for l,r in itertools.combinations(forms,2):
  for lc,rc in itertools.product((0,1),repeat=2):
   H=anf([G[x^w] if (((x&l).bit_count()%2)^lc) and (((x&r).bit_count()%2)^rc) else G[x] for x in range(1<<D)])
   nz=[(i,x)for i,x in enumerate(H)if i.bit_count()>1 and x];dirs=set(x for _,x in nz);degree=max((i.bit_count()for i,_ in nz),default=1);rows=[0]*D
   if degree==2 and len(dirs)==1:
    for i,x in nz:
     a,b=[j for j in range(D)if i>>j&1];rows[a]^=1<<b;rows[b]^=1<<a
   rank=0;bb={}
   for z in rows:
    while z:
     p=z.bit_length()-1
     if p not in bb:bb[p]=z;rank+=1;break
     z^=bb[p]
   print('candidate',w,l,r,lc,rc,'dirs',dirs,'degree',degree,'rank',rank)
