import mmap,struct,collections,sys,numpy as np
from pathlib import Path
p=Path(sys.argv[1]);f=p.open('rb');mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
rn=struct.unpack_from('<I',mm,28)[0];o=104
for _ in range(rn):t,n=struct.unpack_from('<QQ',mm,o);o+=16+n
sec={}
while o<len(mm):t,n=struct.unpack_from('<QQ',mm,o);sec[t]=(o+16,n);o+=16+n
op=np.frombuffer(mm,dtype=np.uint8,count=sec[1][1],offset=sec[1][0]);off,n=sec[11];nt=struct.unpack_from('<Q',mm,off)[0];ends=struct.unpack_from('<'+'Q'*nt,mm,off+8);i=off+8+8*nt
tags=[mm[i+a:i+b].decode()for a,b in zip([0,*ends[:-1]],ends)];tp=np.flatnonzero(op==6);print('tags',len(tags),len(tp),'size',len(op));c=collections.Counter();stack=[];st=collections.defaultdict(list)
for ix,t in zip(tp,tags):
 c[t]+=1
 if t.startswith('@enter:'):stack.append((t[7:],int(ix)))
 elif t.startswith('@exit:'):
  if stack and stack[-1][0]==t[6:]:
   name,start=stack.pop();st[name].append((start,int(ix)+1))
  else:print('mismatch',t,stack[-1]if stack else None)
for name,v in sorted(st.items(),key=lambda x:-len(x[1])):
 if any(w in name.lower()for w in ('inverse','norm','zero','flag','test','degree','reduce','div','mul')):
  cnt=sum(np.count_nonzero(((op[a:b]&127)==51)|((op[a:b]&127)==52))for a,b in v)
  print(name,len(v),len(set(b-a for a,b in v)),v[:2],cnt)
print('all names',list(st));
