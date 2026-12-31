"""Exact post-gauge two-dimensional classical optimization on frozen R39+ GEO.
Candidate pair set fixed before any mask; compare clipped counts; strictly
improve or retain original. All adjustments are in span S1..S70, zero T.
"""
from pathlib import Path
import array,hashlib,itertools,json,mmap,struct,sys
import numpy as np
Q=4096;M=4095;D=12;PIN='b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09'
OPEN=110330467;CLOSE=141416000
A=np.ones(M,dtype=np.int64)
for j in range(1,M):
 a=int(A[j-1])<<1;A[j]=a^4179 if a&4096 else a
L=np.zeros(Q,dtype=np.int64);L[A]=np.arange(M)
def mul(a,b):return np.where((a!=0)&(b!=0),A[(L[a]+L[b])%M],0)
def div(a,b):assert np.all(b!=0);return np.where(a!=0,A[(L[a]-L[b])%M],0)
def trace(a):
 y=a.copy();x=a.copy()
 for _ in range(11):x=mul(x,x);y^=x
 return y
D2=np.zeros(Q,dtype=np.int64)
for j in range(12):D2|=trace(mul(np.arange(Q),1<<j))<<j
DUAL=np.empty(Q,dtype=np.int64);DUAL[D2]=np.arange(Q)
G=A.copy()
for a in A[:68]:G=mul(G,A^a)
# explicit polynomial coefficients, constant 0
P=[0,1]
for a in A[:68]:
 n=[0]*(len(P)+1)
 for i,c in enumerate(P):n[i]^=int(mul(c,a));n[i+1]^=c
 P=n
assert len(P)==70 and P[0]==0
val=np.zeros(M,dtype=np.int64)
for c in reversed(P):val=mul(val,A)^c
assert np.array_equal(val,G)
N=16
INDICES=[68+(4027*j)//N for j in range(N)]
PAIRS=list(itertools.combinations(INDICES,2))
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Emit:
 def __init__(self):self.op=array.array('B');self.q=array.array('I');self.b=array.array('I');self.c=array.array('I')
 def store(self,t,v=0,c=None):
  self.op.append((65 if v else 64)|(128 if c is not None else 0));self.b.append(t)
  if c is not None:self.c.append(c)
 def xor(self,t,c=None):
  self.op.append(66|(128 if c is not None else 0));self.b.append(t)
  if c is not None:self.c.append(c)
 def push(self,c):self.op.append(129);self.c.append(c)
 def pop(self):self.op.append(1)
 def z(self,q,c):self.op.append(144);self.q.append(q);self.c.append(c)
 def clear(self,qs):
  for q in qs:self.store(q)
 def copy(self,src,dst):
  for a,b in zip(src,dst):self.store(b);self.store(b,1,a)
 def linxor(self,src,dst,cols,phase=False):
  for a,col in zip(src,cols):
   v=int(col)
   while v:
    i=(v&-v).bit_length()-1;v&=v-1
    if phase:self.z(dst[i],a)
    else:self.xor(dst[i],a)
 def map(self,src,dst,c,dual=False):
  cols=mul(1<<np.arange(12),c)
  if dual:cols=D2[cols]
  self.linxor(src,dst,cols.tolist())
 def bytes(self,k):
  return {1:self.op,7:self.q,8:self.b,9:self.c}.get(k,array.array('I')).tobytes()
 def counts(self):return [len(self.op),0,0,len(self.q),len(self.b),len(self.c),0,0,0]
def build(nb):
 at=nb
 def alloc(n):
  nonlocal at
  r=list(range(at,at+n));at+=n;return r
 R=[alloc(12)for _ in range(4027)]
 a,b,bb,pivot,ba,bbest=[alloc(12)for _ in range(6)]
 best,count=alloc(5),alloc(5)
 nz,tmp,c0,c1,gt=alloc(5)
 e=Emit()
 # Registered E masks standard raw bit-dot. Exact trace dual and divide by G.
 for j in range(68,M):
  dst=R[j-68];e.clear(dst);cols=div(DUAL[1<<np.arange(12)],G[j])
  e.linxor(list(range(12*j,12*(j+1))),dst,cols.tolist())
 def inc_clipped(c,flag):
  # c4=1 means saturated at exactly 16. flag is zero indicator.
  # old carry=flag AND NOT c4; guard captures c4 before any update.
  e.store(c0);e.xor(c[4]);e.push(c[4]);e.store(c0,1,flag);e.pop();e.xor(c[4])
  carry,next_=c0,c1
  for k in range(4):
   e.store(next_);e.push(carry);e.store(next_,1,c[k]);e.pop()
   e.xor(c[k],carry);carry,next_=next_,carry
  e.xor(c[4],carry)
 def countzeros(aa=None,bb_=None):
  e.clear(count)
  if aa is not None:
   e.clear(bb);e.map(bb_,bb,int(A[68]));cur=bb.copy()
  for j,word in enumerate(R):
   e.store(nz)
   if aa is None:
    for r in word:e.store(nz,1,r)
   else:
    for i,r in enumerate(word):
     e.store(tmp);e.xor(tmp,r);e.xor(tmp,aa[i]);e.xor(tmp,cur[i]);e.store(nz,1,tmp)
   e.xor(nz);inc_clipped(count,nz)
   if aa is not None and j+1<len(R):
    # GF4096 multiplication by 2: cyclic physical labels, linear feedback
    cur=[cur[-1]]+cur[:-1]
    for k in (1,4,6):e.xor(cur[k],cur[0])
 # baseline is candidate (0,0). min(count,16) never treats a worse candidate as better.
 e.clear(ba+bbest);countzeros();e.copy(count,best)
 for idx,(i,j) in enumerate(PAIRS):
  # b=(Ri+Rj)/(Ai+Aj), a=Ri+b Ai. Candidate unique line through two points.
  e.clear(pivot)
  for s,t in zip(R[i-68],pivot):e.xor(t,s)
  for s,t in zip(R[j-68],pivot):e.xor(t,s)
  e.clear(b);e.map(pivot,b,int(div(1,A[i]^A[j])))
  e.copy(R[i-68],a);e.map(b,a,int(A[i]))
  countzeros(a,b)
  # Lexicographic greater comparison, low-to-high overrides at highest unequal bit.
  e.store(gt)
  for x,y in zip(count,best):
   e.xor(y);e.push(x);e.store(gt,1,y);e.pop();e.xor(y)
   e.xor(x);e.push(y);e.store(gt,0,x);e.pop();e.xor(x)
  e.push(gt);e.copy(count,best);e.copy(a,ba);e.copy(b,bbest);e.pop()
  if idx%20==0:print('pairs',idx+1,'ops',len(e.op),flush=True)
 # Store only chosen coefficients across original body. New scratch unregistered.
 # The selected count can be exposed in a separate diagnostic binary.
 search_end=len(e.op)
 delta=Emit()
 for j in range(68,M):
  dst=list(range(12*j,12*(j+1)))
  delta.map(ba,dst,int(G[j]),dual=True);delta.map(bbest,dst,int(mul(G[j],A[j])),dual=True)
 # phase compensation in ORIGINAL syndrome coords before first quantum CX.
 pay=Emit()
 for k in range(1,71):
  qs=list(range(12*(k-1),12*k))
  c=int(P[k])if k<len(P) else 0;d=int(P[k-1])
  pay.linxor(ba,qs,D2[mul(1<<np.arange(12),c)].tolist(),phase=True)
  pay.linxor(bbest,qs,D2[mul(1<<np.arange(12),d)].tolist(),phase=True)
 # Reapply exact same delta after final source mask read, before original closing.
 close=Emit();close.clear(list(range(nb,at)))
 return e,delta,pay,close,at,{'best_count_bits':best,'a_bits':ba,'b_bits':bbest,'normalized_start':R[0][0],'search_end_ops':search_end}
def sections(m):
 nr=struct.unpack_from('<I',m,28)[0];pos=104
 for _ in range(nr):
  tag,n=struct.unpack_from('<QQ',m,pos);assert tag==0;pos+=16+n
 rend=pos;sec={}
 while pos<len(m):
  k,n=struct.unpack_from('<QQ',m,pos);pos+=16;assert k not in sec;sec[k]=(pos,n);pos+=n
 assert pos==len(m);return rend,sec
def offsets(op,cut):
 a=op[:cut]
 return {1:cut,2:4*int(np.count_nonzero((a&48)==48)),3:4*int(np.count_nonzero((a&48)==48)),4:4*int(np.count_nonzero((a&48)==48)),5:4*int(np.count_nonzero((a&48)==32)),6:4*int(np.count_nonzero((a&48)==32)),7:4*int(np.count_nonzero((a&48)==16)),8:4*int(np.count_nonzero(a&64)),9:4*int(np.count_nonzero(a&128))}
def main():
 source,out,receipt=map(Path,sys.argv[1:]);assert sha(source)==PIN
 with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as m:
  rend,sec=sections(m);nq,nb=struct.unpack_from('<II',m,20);assert nq==900
  op=np.frombuffer(m,dtype='u1',offset=sec[1][0],count=sec[1][1])
  assert op[OPEN]==33
  cuts=[offsets(op,i)for i in (OPEN,CLOSE)]
  s,de,pa,z,end,meta=build(nb)
  first=[s,de,pa];second=[de,z]
  delta=[sum(e.counts()[i]for e in first+second)for i in range(9)]
  hd=bytearray(m[:104]);old=list(struct.unpack_from('<9Q',hd,32));new=[a+b for a,b in zip(old,delta)]
  struct.pack_into('<I',hd,24,end);struct.pack_into('<9Q',hd,32,*new)
  with out.open('wb')as fo:
   fo.write(hd);fo.write(m[104:rend])
   for k,(off,n)in sorted(sec.items()):
    x=[e.bytes(k)for e in first];y=[e.bytes(k)for e in second]
    a=cuts[0].get(k,n);b=cuts[1].get(k,n);assert 0<=a<=b<=n
    fo.write(struct.pack('<QQ',k,n+sum(map(len,x+y))))
    def src(lo,hi):
     for i in range(lo,hi,4<<20):fo.write(m[off+i:off+min(i+(4<<20),hi)])
    src(0,a)
    for v in x:fo.write(v)
    src(a,b)
    for v in y:fo.write(v)
    src(b,n)
  with out.open('rb')as fo,mmap.mmap(fo.fileno(),0,access=mmap.ACCESS_READ)as cm:
   re,ss=sections(cm);assert re==rend and cm[:104]==hd and cm[104:rend]==m[104:rend]
   for k,(off,n)in sorted(sec.items()):
    x=[e.bytes(k)for e in first];y=[e.bytes(k)for e in second];a=cuts[0].get(k,n);b=cuts[1].get(k,n);no,nn=ss[k];cur=no
    def check(lo,hi):
     nonlocal cur
     for i in range(lo,hi,4<<20):
      size=min(i+(4<<20),hi)-i;assert cm[cur:cur+size]==m[off+i:off+i+size];cur+=size
    check(0,a)
    for v in x:assert cm[cur:cur+len(v)]==v;cur+=len(v)
    check(a,b)
    for v in y:assert cm[cur:cur+len(v)]==v;cur+=len(v)
    check(b,n);assert cur==no+nn
  del op
 outmeta={'source_sha256':PIN,'candidate_sha256':sha(out),'source_ops':old[0],'candidate_ops':new[0],'static_T_like':new[1],'width':nq,'old_bits':nb,'new_bits':end,'cuts':[OPEN,CLOSE],'candidate_pairs':PAIRS,'counter_cap':16,'source_sections_verified':True,'raw_source_untouched':True,'selector':meta,'added_ops':delta[0],'added_quantum_T':0,'added_conditional_Z':len(pa.q),'scope':'monotone post-gauge 2D candidate line search over classical masks; exact trace compensation and restored mask; native replay separately required'}
 receipt.write_text(json.dumps(outmeta,indent=2));print(json.dumps({k:v for k,v in outmeta.items()if k not in ('candidate_pairs','selector')}),flush=True)
if __name__=='__main__':main()
