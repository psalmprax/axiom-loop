import sys,mmap,struct
from pathlib import Path
import numpy as np
p=Path(sys.argv[1]);lo=int(sys.argv[2]);hi=int(sys.argv[3])
with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
 pos=104
 for _ in range(struct.unpack_from('<I',mm,28)[0]):pos+=16+struct.unpack_from('<Q',mm,pos+8)[0]
 sec={}
 while pos<len(mm):
  k,n=struct.unpack_from('<QQ',mm,pos);pos+=16;sec[k]=(pos,n);pos+=n
 def arr(k):o,n=sec[k];return np.frombuffer(mm,dtype='u1' if k==1 else '<u4',offset=o,count=n//(1 if k==1 else 4))
 op=arr(1);m=op[:lo]; ix={k:int(np.count_nonzero(m&48==bits)) for k,bits in [(2,48),(3,48),(4,48),(5,32),(6,32),(7,16)]}
 ix[8]=int(np.count_nonzero(m&64));ix[9]=int(np.count_nonzero(m&128))
 ar={k:arr(k) for k in range(2,10)}
 for i in range(lo,hi):
  o=int(op[i]);base=o&127
  kq={16:[7],32:[5,6],48:[2,3,4],0:[]}[o&48];kv=kq+([8] if o&64 else [])+([9] if o&128 else [])
  vals=[]
  for k in kv:vals.append(int(ar[k][ix[k]]));ix[k]+=1
  print(i,{0:'N',1:'POP',3:'?',6:'?',16:'Z',17:'X',18:'R',32:'CZ',33:'CX',34:'SWAP',48:'CCZ',49:'CCX',50:'CSWAP',64:'B?',65:'B?',66:'B?',80:'HMR'}.get(base,base),*vals,'cond' if o&128 else '')
 del ar,op,m
