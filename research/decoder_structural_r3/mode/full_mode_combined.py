"""Exact post-gauge full12 mode extension on pinned 889Q Cost58 cancelled decoder.
Existing source adaptive 6-bit shift, phase, key arithmetic, scan and closing unchanged.
"""
from adaptive_gauge import *
from pathlib import Path
PIN='0f50fc4da804f5118948f6fed905d55683b91663747fadbc8e4e4e2725445def'
OPEN=10963292;CLOSE=26471899;D=Path(__file__).parent
scan=np.loadtxt(D/'scan-masks.tsv',dtype=np.int64);words=np.sort(scan[:,2:14],axis=1);assert len(words)==4026 and np.all(np.diff(words,axis=1)==1)
reg=words[:,0]<49140;idx=np.sort(words[reg,0]//12);assert len(idx)==4025
missing=sorted(set(range(4095))-set(idx));assert len(missing)==70 and 2730 in missing
# Source physical normalized linear chart and syndrome field-basis map, exact fixed proof.
CH=np.array([2048,512,128,2080,2568,642,1184,296,2122,2578,2692,673],dtype=np.int64)
LROWS=np.array([1601,1600,3202,3200,3908,2304,2248,512,400,1024,800,2048],dtype=np.int64)
def lin(x,cols):
 y=np.zeros_like(x)
 for i,c in enumerate(cols):y^=np.where((x>>i)&1,c,0)
 return y
chart=lin(np.arange(Q),CH);assert len(set(chart))==Q;ich=np.empty(Q,dtype=np.int64);ich[chart]=np.arange(Q)
# L^T maps physical phase masks to original phase masks.
lt=lin(np.arange(Q),LROWS);assert len(set(lt))==Q;ilt=np.empty(Q,dtype=np.int64);ilt[lt]=np.arange(Q)
B=[0,1]
for j in missing:
 if j==2730:continue
 n=[0]*(len(B)+1)
 for i,c in enumerate(B):n[i]^=int(mul(c,A[j]));n[i+1]^=c
 B=n
assert len(B)==71 and B[0]==0
PIVOT=list(range(49458,49446,-1));INPUT=[list(range(12*i,12*(i+1)))for i in idx]+[PIVOT]
def mode_build(nb):
 at=nb
 def alloc(n):
  nonlocal at
  v=list(range(at,at+n));at+=n;return v
 e=Emit();ws=[alloc(12)for _ in range(4096)];t,best_value=alloc(12),alloc(12);count,best_count=alloc(12),alloc(12);diff,gt,eq,c0,c1=alloc(5)
 for j,w in enumerate(ws):
  if j<4026:e.copy(INPUT[j],w)
  else:e.clear(w)
 def cmp(a,b):
  e.store(gt)
  for x,y in zip(a,b):
   e.store(diff);e.xor(diff,x);e.xor(diff,y);e.store(gt,0,diff);e.push(diff);e.store(gt,1,x);e.pop()
 def cswap(a,b):
  cmp(a,b);e.push(gt)
  for x,y in zip(a,b):e.xor(x,y);e.xor(y,x);e.xor(x,y)
  e.pop()
 # Padded 70 zero keys: unsigned sort, skip first70 positions, exact multiplicity.
 comparisons=0;k=2
 while k<=len(ws):
  j=k//2
  while j:
   for i in range(len(ws)):
    l=i^j
    if l>i:cswap(ws[i],ws[l])if i&k==0 else cswap(ws[l],ws[i]);comparisons+=1
   j//=2
  k*=2
 assert comparisons==159744
 e.clear(count+best_count+t+best_value)
 def inc(c):
  e.store(c0,1);a,b=c0,c1
  for x in c[:-1]:
   e.store(b);e.push(a);e.store(b,1,x);e.pop();e.xor(x,a);a,b=b,a
  e.xor(c[-1],a)
 for w in ws[70:]:
  e.store(eq,1)
  for a,b in zip(t,w):e.store(diff);e.xor(diff,a);e.xor(diff,b);e.store(eq,0,diff)
  e.xor(eq);e.push(eq);e.clear(count);e.copy(w,t);e.pop();inc(count);cmp(count,best_count);e.push(gt);e.copy(count,best_count);e.copy(t,best_value);e.pop()
 delta=Emit()
 for w in INPUT:
  for x,y in zip(best_value,w):delta.xor(y,x)
 pay=Emit()
 for k in range(1,71):
  raw=D2[mul(ich[1<<np.arange(12)],B[k])];cols=ilt[raw];pay.linxor(best_value,list(range(12*(k-1),12*k)),cols.tolist(),phase=True)
 close=Emit();close.clear(list(range(nb,at)))
 return e,delta,pay,close,at,{'mode_bits':best_value,'mode_count_bits':best_count,'comparator_count':comparisons,'search_ops':len(e.op),'padding_zero_keys':70}
def main():
 source,out,receipt=map(Path,sys.argv[1:]);assert sha(source)==PIN
 with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as m:
  rend,sec=sections(m);nq,nb=struct.unpack_from('<II',m,20);old=list(struct.unpack_from('<9Q',m,32));assert nq==889 and nb==55262
  op=np.frombuffer(m,dtype='u1',offset=sec[1][0],count=sec[1][1]);assert len(op)==49659989
  assert op[OPEN]==6 and op[CLOSE]==33
  for i in (OPEN,CLOSE):assert np.count_nonzero(op[:i]==129)==np.count_nonzero(op[:i]==1)
  cuts=[offsets(op,i)for i in (OPEN,CLOSE)];s,de,pa,z,end,meta=mode_build(nb)
  first=[s,pa,de];second=[de,z]
  add=[sum(e.counts()[i]for e in first+second)for i in range(9)];new=[a+b for a,b in zip(old,add)]
  hd=bytearray(m[:104]);struct.pack_into('<I',hd,24,end);struct.pack_into('<9Q',hd,32,*new)
  with out.open('wb')as fo:
   fo.write(hd);fo.write(m[104:rend])
   for k,(off,n)in sorted(sec.items()):
    xs=[e.bytes(k)for e in first];ys=[e.bytes(k)for e in second]
    a=cuts[0].get(k,n);b=cuts[1].get(k,n);assert 0<=a<=b<=n;fo.write(struct.pack('<QQ',k,n+sum(map(len,xs+ys))))
    def src(lo,hi):
     for i in range(lo,hi,4<<20):fo.write(m[off+i:off+min(i+(4<<20),hi)])
    src(0,a)
    for v in xs:fo.write(v)
    src(a,b)
    for v in ys:fo.write(v)
    src(b,n)
  with out.open('rb')as fo,mmap.mmap(fo.fileno(),0,access=mmap.ACCESS_READ)as cm:
   re,ss=sections(cm);assert re==rend and cm[:104]==hd and cm[104:rend]==m[104:rend]
   for k,(off,n)in sorted(sec.items()):
    xs=[e.bytes(k)for e in first];ys=[e.bytes(k)for e in second];a=cuts[0].get(k,n);b=cuts[1].get(k,n);no,nn=ss[k];cur=no
    def check(lo,hi):
     nonlocal cur
     for i in range(lo,hi,4<<20):sz=min(i+(4<<20),hi)-i;assert cm[cur:cur+sz]==m[off+i:off+i+sz];cur+=sz
    check(0,a)
    for v in xs:assert cm[cur:cur+len(v)]==v;cur+=len(v)
    check(a,b)
    for v in ys:assert cm[cur:cur+len(v)]==v;cur+=len(v)
    check(b,n);assert cur==no+nn
  del op
 meta={'source_sha256':PIN,'candidate_sha256':sha(out),'source_ops':old[0],'candidate_ops':new[0],'static_T_like':new[1],'width':nq,'old_bits':nb,'new_bits':end,'cuts':[OPEN,CLOSE],'mode':meta,'added_ops':add[0],'added_quantum_T':0,'added_conditional_Z':len(pa.q),'source_sections_verified':True,'scope':'exact full12 normalized mode shift and phase paid after original 6-bit gauge; native core and closing unchanged; no full score claim until test'};receipt.write_text(json.dumps(meta,indent=2));print(json.dumps(meta))
if __name__=='__main__':main()
