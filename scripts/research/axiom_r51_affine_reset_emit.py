"""R51 affine-result measurement reset: replace exact guarded or unguarded CCX whose
post-gate target is a known affine function f of other wires. HMR old t,
correct its phase using the original controls and f, then prepare f.
No data-dependent selection, no new quantum wire. Source hash proof required.
"""
from pathlib import Path
import argparse,struct,json
import numpy as np
from omega_r9_prune_clean import parse,sha

def emit(src,dst,proof):
 h,counts,regend,secs,nq=parse(src)
 if dst.exists() or src.resolve()==dst.resolve():raise ValueError('new output required')
 nb=struct.unpack_from('<I',h,24)[0]
 events={};pairs=[]
 for l in proof.read_text().splitlines():
  st,opcode,a,b,t,count,*terms=map(int,l.split())
  if opcode not in (49,177) or st in events or len(terms)!=count or not (0<=st<counts[0]) or len(set(terms))!=count or any(q==t or not 0<=q<=nq for q in terms):raise ValueError('invalid affine certificate')
  i=nb+len(pairs);pairs.append((st,a,b,t,terms));new=[(80,(t,),i,None),(160,(a,b),None,i)]
  for q in terms:
   if q==nq:new.append((128,(),None,i))
   else:new.append((144,(q,),None,i))
  for q in terms:
   if q==nq:new.append((17,(t,),None,None))
   else:new.append((33,(q,t),None,None))
  events[st]=(opcode,(a,b,t),new)
 if not pairs:raise ValueError('no affine reset certificates')
 op=np.memmap(src,dtype='u1',mode='r',offset=secs[1][0],shape=(counts[0],));pos=sorted(events)
 # Offset of every operand column immediately before each selected event.
 masks={2:lambda x:(x&48)==48,5:lambda x:(x&48)==32,7:lambda x:(x&48)==16,8:lambda x:(x&64)!=0,9:lambda x:(x&128)!=0}
 ords={k:{} for k in masks};old={k:0 for k in masks};j=0
 for start in range(0,len(op),1<<22):
  stop=min(len(op),start+(1<<22));k=np.searchsorted(pos,stop);block=op[start:stop]
  for col,fn in masks.items():
   m=fn(block)
   if k>j:
    pref=np.concatenate((np.zeros(1,dtype=np.int64),np.cumsum(m,dtype=np.int64)))
    for i in pos[j:k]:ords[col][i]=old[col]+int(pref[i-start])
   old[col]+=int(m.sum())
  j=k
 cols={k:[] for k in range(1,10)}
 for i in pos:
  opcode,old_q,new=events[i];assert op[i]==opcode
  guarded=bool(opcode&128)
  if guarded:
   cond=int(np.memmap(src,dtype='<u4',mode='r',offset=secs[9][0]+4*ords[9][i],shape=(1,))[0]);new=[(129,(),None,cond)]+new+[(1,(),None,None)]
  ix=ords[2][i];assert tuple(int(np.memmap(src,dtype='<u4',mode='r',offset=secs[k][0]+4*ix,shape=(1,))[0]) for k in (2,3,4))==old_q
  added={k:[] for k in range(1,10)}
  for o,q,bit,cond in new:
   added[1].append(o);start={0:0,1:7,2:5,3:2}[len(q)]
   for j,w in enumerate(q):added[start+j].append(w)
   if bit is not None:added[8].append(bit)
   if cond is not None:added[9].append(cond)
  for col in cols:
   k=2 if col in (2,3,4) else 5 if col in (5,6) else col
   offset=i if col==1 else ords[k][i]
   remove=int(col in (1,2,3,4) or (col==9 and guarded))
   if added[col] or remove:cols[col].append((offset,remove,added[col]))
 delta={k:sum(len(v)-rm for _,rm,v in a) for k,a in cols.items()}
 newcounts=counts[:]
 for j,k in enumerate((1,2,5,7,8,9)):newcounts[j]+=delta[k]
 header=bytearray(h);struct.pack_into('<I',header,24,nb+len(pairs));struct.pack_into('<9Q',header,32,*newcounts)
 def stream(col):
  off,n=secs[col];size=1 if col==1 else 4;cur=0
  with src.open('rb') as f:
   def copy(a,b):
    f.seek(off+size*a);left=size*(b-a)
    while left:
     chunk=f.read(min(left,4<<20));assert chunk;left-=len(chunk);yield chunk
   if col not in cols:yield from copy(0,n//size);return
   for at,rm,vals in cols[col]:
    assert at>=cur;yield from copy(cur,at);yield bytes(vals) if col==1 else struct.pack('<'+'I'*len(vals),*vals);cur=at+rm
   yield from copy(cur,n//size)
 with dst.open('xb') as f,src.open('rb') as orig:
  f.write(header);orig.seek(104);f.write(orig.read(regend-104))
  for k,(off,n) in sorted(secs.items()):
   size=1 if k==1 else 4;newn=n+size*delta.get(k,0);f.write(struct.pack('<QQ',k,newn));w=0
   for data in stream(k):f.write(data);w+=len(data)
   assert w==newn
 nh,nc,ne,ns,nq2=parse(dst);assert nh==header and nc==newcounts and nq2==nq and ne==regend
 with dst.open('rb') as f:
  for k,(off,n) in sorted(ns.items()):
   f.seek(off);w=0
   for data in stream(k):assert f.read(len(data))==data;w+=len(data)
   assert w==n
 return {'resets':len(pairs),'added_bits':len(pairs),'static_toffoli_removed':len(pairs),'source_sha256':sha(src),'candidate_sha256':sha(dst),'exact_column_readback':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('proof',type=Path);a=p.parse_args();print(json.dumps(emit(a.source,a.output,a.proof),indent=2))
