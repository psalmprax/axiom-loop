"""Conservative literal 36-wire canonical block match, forward/reverse pattern.
Only patch fully operand-bound, injective unguarded CX/CCX windows; preserve all other columns."""
from pathlib import Path
import numpy as np,mmap,struct,json,hashlib,sys,collections
P=Path(__file__).parent
prior=json.loads((P/'prior-plan.json').read_text());terms=prior['terms']
new=[tuple(o)for o in json.loads((P/'literal-ops.json').read_text())]
assert sum(x[0]==33 for x in new)==357 and sum(x[0]==49 for x in new)==42
def piv(x):return [i for i in range(12)if x>>i&1]
old=[]
for a,b,c in terms:
 i,j,k=piv(a)[0],piv(b)[0]+12,piv(c)[0]+24
 l=[(u,i)for u in piv(a)[1:]];r=[(u+12,j)for u in piv(b)[1:]];t=[(k,u+24)for u in piv(c)[1:]]
 old.extend((33,*x)for x in l+r+t);old.append((49,i,j,k));old.extend((33,*x)for x in t[::-1]+r+l)
assert len(old)==1086
star=[];prev=[(-1,1)]*3
def transition(axis,p,m):
 q,oldm=prev[axis]
 def fan(p,d):
  for i in piv(d):
   if i!=p:
    a,b=(p,i)if axis==2 else(i,p);star.append((33,axis*12+a,axis*12+b))
 if p==q:fan(p,oldm^m)
 else:
  if q>=0:fan(q,oldm)
  if p>=0:fan(p,m)
 prev[axis]=(p,m)
for t,j in enumerate(prior['order']):
 for k,m in enumerate(terms[j]):transition(k,prior['pivots'][k][t],m)
 star.append((49,prior['pivots'][0][t],12+prior['pivots'][1][t],24+prior['pivots'][2][t]))
for k in range(3):transition(k,-1,1)
assert len(star)==600
patterns={'1044_forward':old,'1044_reverse':list(reversed(old)),'558_forward':star,'558_reverse':list(reversed(star))}
source,output,receipt=sys.argv[1:]
def sha(path):
 with open(path,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
srcsha=sha(source);assert srcsha=='b6ca3f634ee4778a2f9326064b5b1cf6ab92c74f2054e74f732473bf421249b6'
with open(source,'rb')as src,mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ)as mm:
 nr=struct.unpack_from('<I',mm,28)[0];p=104
 for _ in range(nr):
  k,n=struct.unpack_from('<QQ',mm,p);assert k==0;p+=16+n
 rend=p;sec={}
 while p<len(mm):
  k,n=struct.unpack_from('<QQ',mm,p);assert k not in sec;sec[k]=(p+16,n);p+=16+n
 off,n=sec[1];op=np.frombuffer(mm,dtype=np.uint8,count=n,offset=off)
 q={k:np.frombuffer(mm,dtype='<u4',count=sec[k][1]//4,offset=sec[k][0])for k in range(2,8)}
 candidates=[];counters=collections.Counter();refused=collections.Counter();admitted=collections.Counter()
 for name,tr in patterns.items():
  pattern=bytes(x[0]for x in tr);pos=off
  while (pos:=mm.find(pattern,pos,off+n))>=0:
   candidates.append((pos-off,name));counters[name]+=1;pos+=1
 candidates.sort();matches=[];oldp=0;ord32=ord48=0
 for idx,name in candidates:
  tr=patterns[name];ord32+=int(np.count_nonzero((op[oldp:idx]&48)==32));ord48+=int(np.count_nonzero((op[oldp:idx]&48)==48));oldp=idx
  v32,v48=ord32,ord48;mp={};rev={};good=True
  for o,*ids in tr:
   ks=(5,6)if o==33 else(2,3,4);j=v32 if o==33 else v48
   for a,k in zip(ids,ks):
    b=int(q[k][j])
    if a in mp and mp[a]!=b or b in rev and rev[b]!=a:good=False;break
    mp[a]=b;rev[b]=a
   if not good:break
   v32+=o==33;v48+=o==49
  if not good or len(mp)!=36:refused[name]+=1;continue
  # Only full disjoint blocks admitted. Overlap is a hard failure, not silently counted twice.
  assert not matches or matches[-1][0]+len(patterns[matches[-1][3]])<=idx,(idx,name)
  matches.append((idx,ord32,ord48,name,tuple(mp[i]for i in range(36))));admitted[name]+=1
 print('matched',dict(admitted),'patterns',dict(counters),'refused',dict(refused),flush=True);assert matches
 replacements={k:[]for k in range(1,8)}
 for idx,v32,v48,name,wires in matches:
  tr=patterns[name];oldcx=len(tr)-42
  vv={k:[]for k in range(1,8)}
  # Reverse old block is inverse of product XOR, which is an involution.
  # New block implements same involution regardless of matched orientation.
  for o,*args in new:
   vv[1].append(o)
   for k,i in zip((5,6)if o==33 else(2,3,4),args):vv[k].append(wires[i])
  replacements[1].append((idx,idx+len(tr),bytes(vv[1])))
  for k in (2,3,4,5,6):
   j=v48 if k<5 else v32;l=42 if k<5 else oldcx
   replacements[k].append((j,j+l,struct.pack('<%dI'%len(vv[k]),*vv[k])))
 delta={k:sum(len(v)//(1 if k==1 else 4)-(b-a)for a,b,v in ee)for k,ee in replacements.items()}
 header=bytearray(mm[:104]);counts=list(struct.unpack_from('<9Q',header,32));oldcounts=counts[:]
 counts[0]+=delta[1];counts[2]+=delta[5];struct.pack_into('<9Q',header,32,*counts)
 assert counts[1]==334768 and delta[2]==delta[3]==delta[4]==0 and delta[1]==delta[5]==delta[6]
 def chunks(k):
  off,n=sec[k];stride=1 if k==1 else 4;pos=0
  for a,b,v in replacements.get(k,[]):
   assert pos<=a<b
   for l in range(off+stride*pos,off+stride*a,4<<20):yield mm[l:min(off+stride*a,l+(4<<20))]
   yield v;pos=b
  for l in range(off+stride*pos,off+n,4<<20):yield mm[l:min(off+n,l+(4<<20))]
 with open(output,'wb')as out:
  out.write(header);out.write(mm[104:rend])
  for k,(off,n)in sorted(sec.items()):
   stride=1 if k==1 else 4;newn=n+stride*delta.get(k,0)
   out.write(struct.pack('<QQ',k,newn));w=0
   for d in chunks(k):out.write(d);w+=len(d)
   assert w==newn
 with open(output,'rb')as out:
  assert out.read(104)==header and out.read(rend-104)==mm[104:rend]
  for k,(off,n)in sorted(sec.items()):
   stride=1 if k==1 else 4;newn=n+stride*delta.get(k,0)
   assert struct.unpack('<QQ',out.read(16))==(k,newn)
   for d in chunks(k):assert out.read(len(d))==d
  assert out.read()==b''
 res=dict(source_sha256=srcsha,candidate_sha256=sha(output),matched_calls=len(matches),matched_by_type={k:admitted[k]for k in patterns},opcode_candidates={k:counters[k]for k in patterns},operand_refused={k:refused[k]for k in patterns},
          verified_original_gates=sum(len(patterns[m[3]])for m in matches),cx_removed=-delta[5],old_ops=oldcounts[0],candidate_ops=counts[0],static_T=counts[1],qubits=struct.unpack_from('<I',header,20)[0],original_positions=[[m[0],m[3]]for m in matches],all_other_columns_preserved=True,byte_readback=True)
 del op,q
Path(receipt).write_text(json.dumps(res,indent=2));print({k:v for k,v in res.items()if k!='original_positions'},flush=True)
