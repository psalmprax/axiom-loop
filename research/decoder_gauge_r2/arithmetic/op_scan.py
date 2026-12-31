import mmap,struct,collections,sys,numpy as np
from pathlib import Path
p=Path(sys.argv[1]);f=p.open('rb');mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
rn=struct.unpack_from('<I',mm,28)[0];o=104
for _ in range(rn):t,n=struct.unpack_from('<QQ',mm,o);o+=16+n
sec={}
while o<len(mm):t,n=struct.unpack_from('<QQ',mm,o);sec[t]=(o+16,n);o+=16+n
op=np.frombuffer(mm,dtype=np.uint8,count=sec[1][1],offset=sec[1][0]);print('opcodes',dict(enumerate(np.bincount(op))))
