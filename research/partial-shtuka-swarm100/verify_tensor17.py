"""Independent literal integration/ABI audit for selected ordinary tensor rewrites.
No reliance on archived GEO splicer proof state: parse actual KMB bytes, compute
source and candidate ranks separately, compare every unchanged column segment,
and independently replay complete Boolean polynomial maps as ANF monomial sets.
"""
import argparse,hashlib,json,struct
from pathlib import Path
import numpy as np

def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
class K:
 def __init__(self,path):
  self.path=Path(path);self.sec={};self.regs={};size=self.path.stat().st_size
  with self.path.open('rb')as f:
   self.h=f.read(104);assert len(self.h)==104 and struct.unpack_from('<I',self.h,16)[0]==2
   self.nq,self.nb,self.nr=struct.unpack_from('<3I',self.h,20);self.counts=struct.unpack_from('<9Q',self.h,32)
   for _ in range(self.nr):
    tag,n=struct.unpack('<QQ',f.read(16));assert tag==0 and f.tell()+n<=size;rec=f.read(n);l,c=struct.unpack_from('<II',rec);assert n==8+l+4*c
    name=rec[8:8+l].decode();a=struct.unpack_from('<'+'I'*c,rec,8+l);assert name not in self.regs;self.regs[name]=a
    assert all((x&0x7fffffff)<self.nq if x>>31 else x<self.nb for x in a)
   self.regend=f.tell()
   while f.tell()<size:
    k,z=struct.unpack('<QQ',f.read(16));assert k not in self.sec and 1<=k<=11 and f.tell()+z<=size;self.sec[k]=(f.tell(),z);f.seek(z,1)
   assert f.tell()==size and set(self.sec)==set(range(1,12))
  self.op=np.memmap(self.path,dtype='u1',mode='r',offset=self.sec[1][0],shape=(self.sec[1][1],));assert len(self.op)==self.counts[0]
  self.col={}
  for k,idx in ((2,1),(3,1),(4,1),(5,2),(6,2),(7,3),(8,4),(9,5)):
   off,n=self.sec[k];assert n==4*self.counts[idx];self.col[k]=np.memmap(self.path,dtype='<u4',mode='r',offset=off,shape=(n//4,))if n else np.empty(0,np.uint32)
 def rank(self,points):
  pp=np.array(sorted(set(points)),np.int64);out=np.empty((len(pp),10),np.int64);tails=np.zeros(10,np.int64);j=0
  for a in range(0,len(self.op),1<<22):
   b=min(a+(1<<22),len(self.op));cc=self.op[a:b];z=np.searchsorted(pp,b,side='right');offset=pp[j:z]-a
   # independently count operands via opcode arity/guard flags, not source-window literal assumptions.
   arity=(cc%64)//16
   masks={1:np.ones(len(cc),bool),2:arity==3,3:arity==3,4:arity==3,5:arity==2,6:arity==2,7:arity==1,8:(cc//64)%2==1,9:cc>=128}
   for k,v in masks.items():
    if z>j:
     p=np.empty(len(cc)+1,np.int64);p[0]=0;np.cumsum(v,out=p[1:]);out[j:z,k]=tails[k]+p[offset]
    tails[k]+=int(v.sum())
   j=z
  assert j==len(pp)
  for k in range(1,10):assert tails[k]==(len(self.op)if k==1 else len(self.col[k]))
  return {int(i):out[j]for j,i in enumerate(pp)}
 def literal(self,a,b,ranks):
  i=ranks[a].copy();rows=[]
  for o in self.op[a:b]:
   o=int(o);assert o in(17,33,34,49);arity=(o%64)//16;cols=(7,)if arity==1 else (5,6)if arity==2 else (2,3,4)
   row=[o]
   for k in cols:row.append(int(self.col[k][i[k]]));i[k]+=1
   assert len(set(row[1:]))==len(row)-1 and all(0<=q<self.nq for q in row[1:]);rows.append(row)
  return rows

def poly(rows,qids):
 # Explicit ANF sets of monomial bit masks. Boolean multiplication = union of variable supports.
 s={q:{1<<j}for j,q in enumerate(qids)};peak=1;degree=1
 for o,*q in rows:
  if o==17:s[q[0]]^={0}
  elif o==33:s[q[1]]^=s[q[0]]
  elif o==34:s[q[0]],s[q[1]]=s[q[1]],s[q[0]]
  elif o==49:
   a,b,t=q;z=set()
   for u in s[a]:
    for v in s[b]:
     m=u|v
     if m in z:z.remove(m)
     else:z.add(m)
   s[t]^=z;peak=max(peak,len(s[t]));degree=max(degree,max((m.bit_count()for m in s[t]),default=0))
  else:raise ValueError(o)
 return s,peak,degree

def compare_bytes(fa,fb,oa,ob,n):
 fa.seek(oa);fb.seek(ob);left=n;h=hashlib.sha256()
 while left:
  k=min(left,4<<20);x=fa.read(k);y=fb.read(k);assert len(x)==k and x==y;h.update(x);left-=k
 return h.hexdigest()

def main():
 a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('candidate',type=Path);a.add_argument('plan',type=Path);a.add_argument('literal',type=Path);a.add_argument('out',type=Path);p=a.parse_args();A,B=K(p.source),K(p.candidate);plan=json.loads(p.plan.read_text());ident=sha(p.source);assert ident==plan['source_sha256'];assert A.regs==B.regs and A.regend==B.regend and A.nq==B.nq and A.nb==B.nb and A.nr==B.nr
 wins=sorted(plan['wins'],key=lambda x:x['start']);assert len(wins)==17;lit={}
 for l in p.literal.open():
  if l.startswith('W '):_,s,e=l.split();s,e=int(s),int(e);lit[s]=(e,[])
  else:lit[s][1].append(list(map(int,l.split())))
 oldbounds=[0,len(A.op)];newbounds=[0,len(B.op)];rows=[];delta=0;last=0
 for w in wins:
  x,y=w['start'],w['end'];assert last<=x<y<=len(A.op)and y-x==w['old_ops'];z=x+delta;zz=z+len(w['ops']);assert len(w['ops'])<y-x;delta+=len(w['ops'])-(y-x);oldbounds.extend([x,y]);newbounds.extend([z,zz]);rows.append((w,x,y,z,zz));last=y
 assert -delta==plan['saved_ops'] and len(B.op)==len(A.op)+delta and A.counts[1]==B.counts[1]
 ar,br=A.rank(oldbounds),B.rank(newbounds);checks=[]
 for w,x,y,z,zz in rows:
  orig=A.literal(x,y,ar);tar=B.literal(z,zz,br);assert (y,orig)==lit[x] and tar==w['ops'];assert sum(o[0]==49 for o in orig)==w['old_cost']==sum(o[0]==49 for o in tar)==w['ccx'];ids=sorted({q for e in orig+tar for q in e[1:]});P,m1,d1=poly(orig,ids);Q,m2,d2=poly(tar,ids);assert P==Q
  checks.append({'source':[x,y],'candidate':[z,zz],'physical_wires':len(ids),'source_count':len(orig),'candidate_count':len(tar),'source_anf_max_terms':m1,'candidate_anf_max_terms':m2,'source_anf_max_degree':d1,'candidate_anf_max_degree':d2,'complete_dirty_input_ANF_equal':True})
 byteproof={}
 with p.source.open('rb')as fa,p.candidate.open('rb')as fb:
  compare_bytes(fa,fb,104,104,A.regend-104);assert A.h[:32]==B.h[:32]
  for k in range(1,12):
   ao,an=A.sec[k];bo,bn=B.sec[k];width=1 if k==1 else 4 if k<=9 else 1
   if k>=8:
    assert an==bn;byteproof[k]={'unchanged_bytes':an,'sha':compare_bytes(fa,fb,ao,bo,an)};continue
   oldpos=newpos=0;total=0;segments=0
   for w,x,y,z,zz in rows:
    oa,oe=ar[x][k],ar[y][k];ba,be=br[z][k],br[zz][k];assert oa-oldpos==ba-newpos
    n=(oa-oldpos)*width;compare_bytes(fa,fb,ao+oldpos*width,bo+newpos*width,n);total+=n;segments+=1;oldpos=oe;newpos=be
   assert an-oldpos*width==bn-newpos*width;n=an-oldpos*width;compare_bytes(fa,fb,ao+oldpos*width,bo+newpos*width,n);total+=n;segments+=1;byteproof[k]={'unchanged_bytes':total,'segments':segments}
  # Header op/operand counts independently supported by parsing all columns; trailing metadata unmodified.
  assert all(B.h[j:j+8]==A.h[j:j+8]for j in range(64,104,8))
 res={'source_sha256':ident,'candidate_sha256':sha(p.candidate),'source_ops':len(A.op),'candidate_ops':len(B.op),'qubits':A.nq,'bits':A.nb,'static_T_equal':A.counts[1],'rewrites':checks,'all_original_and_candidate_literal_operands_exact':True,'all_register_metadata_exact':True,'all_unaffected_columns_bytes_exact':True,'all_classical_target_guard_columns_exact':True,'unchanged_bytes_by_column':byteproof,'scope':'independent full actual native integration and exact Boolean ANF over arbitrary dirty physical inputs; no simulation/score promotion'}
 p.out.write_text(json.dumps(res,indent=2,default=int)+'\n');print({k:v for k,v in res.items()if k not in ('rewrites','unchanged_bytes_by_column')},flush=True)
if __name__=='__main__':main()
