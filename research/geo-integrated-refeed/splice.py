"""Exact KMB guarded-linear window replacement, independently verified by check.cpp."""
from pathlib import Path
import numpy as np, struct,json,hashlib,sys
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def parse(p):
 with open(p,'rb')as f:
  h=f.read(104);ver,nq,nb,nr=struct.unpack_from('<4I',h,16);assert ver==2
  for _ in range(nr):
   k,n=struct.unpack('<QQ',f.read(16));assert k==0;f.seek(n,1)
  end=f.tell();sec={}
  while a:=f.read(16):
   k,n=struct.unpack('<QQ',a);assert k not in sec;sec[k]=(f.tell(),n);f.seek(n,1)
  assert f.tell()==p.stat().st_size and len(sec)==11
 return h,end,sec,nq
def col(p,ss,k):
 off,n=ss[k];dt='u1'if k==1 or k>9 else '<u4'
 return np.memmap(p,mode='r',dtype=dt,offset=off,shape=(n//np.dtype(dt).itemsize,))if n else np.empty(0,dtype=dt)
def main(src,plan,dst,receipt):
 h,end,ss,nq=parse(src);op=col(src,ss,1);rows=[]
 for line in plan.read_text().splitlines():
  a,b,g,n,*v=line.split();a,b,g,n=map(int,(a,b,g,n));vec=np.array([list(map(int,x.split(',')))for x in v],dtype=np.int64).reshape(-1,4)
  assert n==len(vec)and 0<=a<b<=len(op)and n<b-a and (not rows or rows[-1][1]<=a)
  assert np.all(np.isin(op[a:b],[33,34,161,162])) and np.all(np.isin(vec[:,0],[33,34,161,162]))
  assert np.all((vec[:,1:3]>=0)&(vec[:,1:3]<nq)) and np.all(vec[:,1]!=vec[:,2])
  assert np.all(vec[:,3]==np.where(vec[:,0]&128,g,-1))
  rows.append((a,b,g,vec))
 if not rows:raise ValueError('no admitted replacements')
 bounds=np.array(sorted({q for a,b,*_ in rows for q in (a,b)}),np.int64)
 ranks={k:np.empty(len(bounds),np.int64)for k in (5,9)};tails={5:0,9:0};j=0
 for a in range(0,len(op),1<<22):
  b=min(a+(1<<22),len(op));c=op[a:b];z=np.searchsorted(bounds,b,side='right')
  for k in (5,9):
   v=(c&48)==32 if k==5 else (c&128)!=0
   if j<z:
    pr=np.empty(len(c)+1,np.int64);pr[0]=0;np.cumsum(v,out=pr[1:]);ranks[k][j:z]=tails[k]+pr[bounds[j:z]-a]
   tails[k]+=int(v.sum())
  j=z
 assert j==len(bounds)
 idx={int(x):j for j,x in enumerate(bounds)}
 edits={k:[]for k in (1,5,6,9)}
 for a,b,g,v in rows:
  x,y=idx[a],idx[b];l,r=int(ranks[5][x]),int(ranks[5][y]);assert r-l==b-a
  gl,gr=int(ranks[9][x]),int(ranks[9][y]);assert gr-gl==int(((op[a:b]&128)!=0).sum())
  assert np.all(col(src,ss,9)[gl:gr]==g)
  edits[1].append((a,b,v[:,0].astype('u1').tobytes()))
  edits[5].append((l,r,v[:,1].astype('<u4').tobytes()))
  edits[6].append((l,r,v[:,2].astype('<u4').tobytes()))
  edits[9].append((gl,gr,v[v[:,0]&128!=0,3].astype('<u4').tobytes()))
 # guard column intervals can be empty, but source guard always appears in each accepted window.
 new={k:ss[k][1]+sum(len(z)-(b-a)*(1 if k==1 else 4)for a,b,z in es)for k,es in edits.items()}
 assert new[5]==new[6]
 nh=bytearray(h);struct.pack_into('<Q',nh,32,new[1]);struct.pack_into('<Q',nh,48,new[5]//4);struct.pack_into('<Q',nh,72,new[9]//4)
 def chunks(k):
  q=col(src,ss,k);p=0
  for a,b,z in edits.get(k,[]):
   assert p<=a<=b<=len(q)
   for i in range(p,a,1<<22):yield q[i:min(a,i+(1<<22))].tobytes()
   if z:yield z
   p=b
  for i in range(p,len(q),1<<22):yield q[i:i+(1<<22)].tobytes()
 with open(src,'rb')as f,open(dst,'xb')as g:
  g.write(nh);f.seek(104);g.write(f.read(end-104))
  for k,(o,n)in ss.items():
   want=new.get(k,n);g.write(struct.pack('<QQ',k,want));actual=0
   for c in chunks(k):g.write(c);actual+=len(c)
   assert actual==want
 hh,ee,s2,nn=parse(dst);assert hh==bytes(nh)and ee==end and nn==nq
 with open(src,'rb')as f,open(dst,'rb')as g:
  f.seek(104);g.seek(104);assert f.read(end-104)==g.read(end-104)
  for k,(o,n)in s2.items():
   g.seek(o);actual=0
   for c in chunks(k):assert g.read(len(c))==c;actual+=len(c)
   assert actual==n
 r=dict(source_sha256=sha(src),candidate_sha256=sha(dst),source_ops=len(op),candidate_ops=new[1],windows=len(rows),literal_saved=len(op)-new[1],source_bytes=src.stat().st_size,candidate_bytes=dst.stat().st_size,exact_column_readback=True,unchanged_metadata=True)
 receipt.write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
