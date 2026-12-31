import mmap,struct,numpy as np,sys
with open(sys.argv[1],'rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
 p=104
 for _ in range(struct.unpack_from('<I',b,28)[0]):k,n=struct.unpack_from('<QQ',b,p);assert k==0;p+=16+n
 sec={}
 while p<len(b):k,n=struct.unpack_from('<QQ',b,p);sec[k]=(p+16,n);p+=16+n
 op=np.frombuffer(b,dtype='u1',offset=sec[1][0],count=sec[1][1])
 for i in range(0,len(op),1000000):
  o=op[i:i+1000000];cnt=np.bincount(o,minlength=256);print(i, 'T',cnt[48]+cnt[49]+cnt[50]+cnt[176]+cnt[177]+cnt[178], 'ccx',cnt[49], 'ccz',cnt[48],'hmr',cnt[80], 'bitwrite',cnt[194], 'push',cnt[129], 'condCZ',cnt[160])
 del op,o
