import sys,mmap,struct,numpy as np
p=sys.argv[1];f=open(p,'rb');mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ);nr=struct.unpack_from('<I',mm,28)[0];o=104
for _ in range(nr):t,n=struct.unpack_from('<QQ',mm,o);o+=16+n
sec={}
while o<len(mm):t,n=struct.unpack_from('<QQ',mm,o);sec[t]=(o+16,n);o+=16+n
op=np.frombuffer(mm,dtype=np.uint8,count=sec[1][1],offset=sec[1][0]);qs={j:np.frombuffer(mm,dtype='<u4',offset=sec[j][0],count=sec[j][1]//4)for j in range(2,10)}
for a,b in zip(map(int,sys.argv[2::2]),map(int,sys.argv[3::2])):
 v=op[:a];cnt=[int(np.count_nonzero(v&48==k))for k in [48,32,16]]+[int(np.count_nonzero(v&64)),int(np.count_nonzero(v&128))];depth=int(np.count_nonzero(v==129)-np.count_nonzero(v==1));del v
 for k in range(a,b):
  ar=op[k]&48;regs=[]
  if ar:
   j={48:0,32:1,16:2}[ar];r=cnt[j];regs=[int(qs[l][r])for l in (range(2,5)if ar==48 else range(5,7)if ar==32 else [7])];cnt[j]+=1
  bits=[]
  if op[k]&64:bits.append(int(qs[8][cnt[3]]));cnt[3]+=1
  if op[k]&128:bits.append(int(qs[9][cnt[4]]));cnt[4]+=1
  print(k,depth,int(op[k]),regs,bits)
  if op[k]==129:depth+=1
  if op[k]==1:depth-=1
