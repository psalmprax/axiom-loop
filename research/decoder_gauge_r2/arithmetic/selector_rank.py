import sys,mmap,struct,numpy as np,csv,json
from pathlib import Path
f=open(sys.argv[1],'rb');mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ);nr=struct.unpack_from('<I',mm,28)[0];o=104
for _ in range(nr):t,n=struct.unpack_from('<QQ',mm,o);o+=16+n
sec={}
while o<len(mm):t,n=struct.unpack_from('<QQ',mm,o);sec[t]=(o+16,n);o+=16+n
op=np.frombuffer(mm,dtype=np.uint8,count=sec[1][1],offset=sec[1][0]);qs={j:np.frombuffer(mm,dtype='<u4',offset=sec[j][0],count=sec[j][1]//4)for j in range(2,8)}
rows=[{k:int(v)for k,v in x.items()}for x in csv.DictReader(open(sys.argv[2]),delimiter='\t')];rows.sort(key=lambda r:r['start']);last=0;cnt=[0,0,0];offsets={}
for a in sorted(set(r['start']for r in rows)):
 v=op[last:a];cnt=[c+int(np.count_nonzero(v&48==k))for c,k in zip(cnt,[48,32,16])];offsets[a]=cnt[:];last=a
def rank(rows):
 b={}
 for r in rows:
  while r:
   p=r.bit_length()-1
   if p not in b:b[p]=r;break
   r^=b[p]
 return len(b)
for r in rows:
 a,b,sel,ncc=r['start'],r['end'],r['control'],r['CCX'];cnt=offsets[a][:]
 ops=[];q=set()
 for k in range(a,b):
  ar=op[k]&48;j={48:0,32:1,16:2}[ar];ix=cnt[j];regs=[int(qs[l][ix])for l in (range(2,5)if ar==48 else range(5,7)if ar==32 else [7])];cnt[j]+=1;last+=1;ops.append((int(op[k]),regs));q.update(regs)
 q.remove(sel);w=sorted(q);pos={x:i for i,x in enumerate(w)};N=len(w)
 def action(s):
  v={x:1<<i for x,i in pos.items()};v[sel]=s<<N
  for o,rs in ops:
   if o==49:
    x,y,z=rs;assert sel in (x,y)and z!=sel
    if s:v[z]^=v[y if x==sel else x]
   elif o==33:
    x,y=rs;assert y!=sel;v[y]^=v[x]
   elif o==34:
    x,y=rs;assert sel not in (x,y);v[x],v[y]=v[y],v[x]
   elif o==17:
    x=rs[0];assert x!=sel;v[x]^=1<<N
   else:raise AssertionError(o)
  return [v[x]for x in w]
 A,B=action(0),action(1);diff=[(x^y)&((1<<N)-1)for x,y in zip(A,B)];r.update(support=N,rank=rank(diff),saving=ncc-rank(diff),ops=ops,wire_order=w,branch0=A,branch1=B)
 print(a,sel,ncc,N,r['rank'],r['saving'],flush=True)
json.dump({'windows':rows,'savings':sum(r['saving']for r in rows)},open(sys.argv[3],'w'),indent=2)
