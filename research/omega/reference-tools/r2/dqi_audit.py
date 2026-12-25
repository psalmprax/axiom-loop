"""Read-only, memory-mapped audit of KMB v2 columnar gate stream and register schema."""
import json,struct,os,collections,hashlib
import numpy as np
from pathlib import Path
import argparse
def parse(p):
 with open(p,'rb') as f:
  h=f.read(104);version,nq,nb,nr,*counts=struct.unpack_from('<4I9Q',h,16);assert version==2
  regs=[]
  for i in range(nr):
   k,n=struct.unpack('<QQ',f.read(16));d=f.read(n);assert k==0
   name_len,items=struct.unpack_from('<II',d)
   name=d[8:8+name_len].decode();vals=struct.unpack_from('<'+'I'*items,d,8+name_len)
   assert n==8+name_len+items*4
   regs.append((name,vals))
  sections={}
  while f.tell()<os.stat(p).st_size:
   k,n=struct.unpack('<QQ',f.read(16));sections[k]=(f.tell(),n);f.seek(n,1)
  assert f.tell()==os.stat(p).st_size
 return (nq,nb,nr,counts,regs,sections)
def main():
 a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('receipt');args=a.parse_args();p=args.source
 nq,nb,nr,counts,regs,sec=parse(p)
 qregs=np.zeros(nq,dtype=np.int64)
 for name,vals in regs:
  for v in vals:
   if v&0x80000000:qregs[v&0x7fffffff]+=1
 print('nq',nq,'nb',nb,'nr',nr,'qubit-bearing regs',sum(any(v&0x80000000 for v in vs) for _,vs in regs),flush=True)
 total=np.zeros(nq,dtype=np.int64)
 for k in range(2,8):
  off,n=sec[k];a=np.memmap(p,mode='r',dtype='<u4',offset=off,shape=(n//4,))
  for i in range(0,len(a),1<<21):
   x=a[i:i+(1<<21)];assert x.max()<nq
   total+=np.bincount(x,minlength=nq)
  print('column',k,'count',len(a),flush=True)
 off,n=sec[1];op=np.memmap(p,mode='r',dtype='u1',offset=off,shape=(n,));hist=np.zeros(256,dtype=np.int64)
 for i in range(0,n,1<<23):hist+=np.bincount(op[i:i+(1<<23)],minlength=256)
 order=sorted(range(nq),key=lambda q:int(total[q]))
 rec={'qubits':nq,'bits':nb,'registers':nr,'operations':counts[0],'opcode_histogram':{str(k):int(v) for k,v in enumerate(hist) if v},'unused_wires':[q for q in range(nq) if not total[q]],'unregistered_unused_wires':[q for q in range(nq) if not (total[q] or qregs[q])],'least_used':[{'q':q,'operands':int(total[q]),'register_appearances':int(qregs[q])} for q in order[:30]],'qubit_register_count':int(np.count_nonzero(qregs)),'operand_counts':total.tolist(),'register_appearances':qregs.tolist(),'source_sections':{str(k):list(v) for k,v in sec.items()}}
 Path(args.receipt).write_text(json.dumps(rec,indent=2)+'\n')
 print('unused',rec['unused_wires'],'least',rec['least_used'][:8],flush=True)
if __name__=='__main__':main()
