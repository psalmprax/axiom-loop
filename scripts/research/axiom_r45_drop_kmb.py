"""Emit only exact zero unconditional CCX deletions, preserve all else."""
import argparse,struct,mmap,json,hashlib
import numpy as np
from pathlib import Path
def main():
 a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('proposals',type=Path);a.add_argument('out',type=Path);p=a.parse_args()
 drops=[]
 for row in p.proposals.read_text().splitlines():
  i,kind,op,*q=row.split()
  if kind=='DROP' and op=='49':drops.append((int(i),tuple(map(int,q))))
 assert drops and len(set(i for i,_ in drops))==len(drops)
 with p.source.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
  off=104;nr=struct.unpack_from('<I',mm,28)[0]
  for _ in range(nr):
   assert struct.unpack_from('<Q',mm,off)[0]==0;off+=16+struct.unpack_from('<Q',mm,off+8)[0]
  regend=off;sec={}
  while off<len(mm):
   k,n=struct.unpack_from('<QQ',mm,off);sec[k]=(off+16,n);off+=16+n
  op=np.frombuffer(mm,dtype=np.uint8,count=sec[1][1],offset=sec[1][0]);inds=np.flatnonzero((op&48)==48)
  ix=np.searchsorted(inds,[i for i,_ in drops]);assert all(inds[j]==i and op[i]==49 for j,(i,_) in zip(ix,drops))
  for j,(_,qs) in zip(ix,drops):
   assert tuple(struct.unpack_from('<I',mm,sec[k][0]+4*int(j))[0] for k in (2,3,4))==qs
  hdr=bytearray(mm[:104]);struct.pack_into('<Q',hdr,32,sec[1][1]-len(drops));struct.pack_into('<Q',hdr,40,sec[2][1]//4-len(drops))
  with p.out.open('xb') as out:
   out.write(hdr);out.write(mm[104:regend])
   for k in range(1,12):
    start,n=sec[k];stride=1 if k==1 else 4
    indices=[i for i,_ in drops] if k==1 else [int(j) for j in ix] if 2<=k<=4 else []
    out.write(struct.pack('<QQ',k,n-stride*len(indices)));pos=start
    for i in indices:
     target=start+i*stride;out.write(mm[pos:target]);pos=target+stride
    out.write(mm[pos:start+n])
  del op,inds
 print(json.dumps(dict(drops=len(drops),source_static=317271,candidate_static=317271-len(drops),sha256=hashlib.file_digest(p.out.open('rb'),'sha256').hexdigest())))
if __name__=='__main__':main()
