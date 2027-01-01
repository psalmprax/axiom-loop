"""Exact shared-selector bilinear rank compression on two real native decoder windows.
Preserve every other KMB column and register byte; no clean target assumption.
"""
from pathlib import Path
import hashlib,json,mmap,struct,random,sys,collections
import numpy as np
P=Path(__file__).resolve().parent
PINS={'cost58':'66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b','cost52':'69125120a53eb04af8608ce6626d51e6113b1404700ccb1cded67519147945df'}
WINDOWS=[(14075408,14075500),(37709575,37709659)]
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sections(mm):
 pos=104
 for _ in range(struct.unpack_from('<I',mm,28)[0]):
  k,n=struct.unpack_from('<QQ',mm,pos);assert k==0;pos+=16+n
 rend=pos;sec={}
 while pos<len(mm):
  k,n=struct.unpack_from('<QQ',mm,pos);pos+=16;assert k not in sec;sec[k]=(pos,n);pos+=n
 assert pos==len(mm);return rend,sec

def getarr(mm,sec,k):
 o,n=sec[k];return np.frombuffer(mm,dtype='u1'if k==1 else '<u4',offset=o,count=n//(1 if k==1 else 4))
def piv(x):
 while x:
  b=x&-x;yield b.bit_length()-1;x^=b

def coeff(rows):
 B={}
 for i,x in enumerate(rows):
  t=1<<i
  while x:
   j=x.bit_length()-1
   if j in B:y,k=B[j];x^=y;t^=k
   else:B[j]=(x,t);break
  assert x
 def find(x):
  t=0
  while x:
   j=x.bit_length()-1;y,k=B[j];x^=y;t^=k
  return t
 return find

def restore(rows):
 a=rows[:];g=[]
 for i in range(12):
  j=next(j for j in range(i,12)if a[j]>>i&1)
  if j!=i:
   a[i],a[j]=a[j],a[i];g.extend([(i,j),(j,i),(i,j)])
  for j in range(12):
   if j!=i and a[j]>>i&1:a[j]^=a[i];g.append((i,j))
 assert a==[1<<i for i in range(12)]
 return g

def colored_bridge(M):
 # Exact Delta-edge-coloring: complete bipartite incidence graph to a regular
 # multigraph using dummy edges, then remove perfect matchings. All real CX
 # commute (controls in A, targets in B), so each matching is a valid layer.
 E=[[int(M[j]>>i&1)for j in range(12)]for i in range(12)];real=[x[:]for x in E]
 da=[sum(row)for row in E];db=[sum(E[i][j]for i in range(12))for j in range(12)];D=max(da+db)
 for i in range(12):
  while da[i]<D:
   j=next(j for j in range(12)if db[j]<D);E[i][j]+=1;da[i]+=1;db[j]+=1
 g=[]
 for _ in range(D):
  match=[-1]*12
  def augment(i,seen):
   for j in range(12):
    if E[i][j]and j not in seen:
     seen.add(j)
     if match[j]<0 or augment(match[j],seen):match[j]=i;return True
   return False
  assert all(augment(i,set())for i in range(12))
  for j,i in enumerate(match):
   E[i][j]-=1
   if real[i][j]:g.append((33,i,12+j));real[i][j]-=1
 assert not any(c for row in real for c in row)and len(g)==sum(x.bit_count()for x in M)
 return g,D

def build_bridge(M,seed,trials=2400):
 rng=random.Random(seed);best=[(33,j,12+i)for i,row in enumerate(M)for j in piv(row)];direct=len(best)
 for r in range(trials):
  rows=[1<<i for i in range(12)];rem=list(range(12));active=[];setup=[]
  while rem:
   get=coeff(rows);choices=[(get(M[i]).bit_count(),i,get(M[i]))for i in rem];choices.sort();nchoose=min(len(choices),1+(r%3));_,i,w=choices[rng.randrange(nchoose)]
   pp=list(piv(w));p=rng.choice(pp)
   for j in pp:
    if j!=p:rows[p]^=rows[j];active.append((33,j,p));setup.append((j,p))
   assert rows[p]==M[i];active.append((33,p,12+i));rem.remove(i)
  cleanup=restore(rows);cleanup=min(cleanup,setup[::-1],key=len);cand=active+[(33,a,b)for a,b in cleanup]
  if len(cand)<len(best):best=cand
 # Exact bridge on arbitrary two dirty banks; classical affine rows independently replayed.
 rows=[1<<i for i in range(24)]
 for op,a,b in best:rows[b]^=rows[a]
 assert rows==[1<<i for i in range(12)]+[(1<<(12+i))^M[i]for i in range(12)]
 return best,dict(direct_cx=direct,best_cx=len(best),trials=trials)

def anz(g,ids):
 dm={q:i for i,q in enumerate(ids)};x=[{1<<i}for i in range(len(ids))]
 for op,*q in g:
  q=[dm[z]for z in q]
  if op==33:x[q[1]]^=x[q[0]]
  elif op==34:x[q[0]],x[q[1]]=x[q[1]],x[q[0]]
  elif op==49:
   z=set()
   for a in x[q[0]]:
    for b in x[q[1]]:
     v=a|b
     if v in z:z.remove(v)
     else:z.add(v)
   x[q[2]]^=z
  else:raise ValueError((op,q))
 return x

def local_depth(gs):
 last=collections.defaultdict(int)
 for op,*q in gs:
  d=1+max(last[x]for x in q)
  for x in q:last[x]=d
 return max(last.values())

def get_window(op,cols,a,b):
 idx=[int(np.count_nonzero((op[:a]&48)==j))for j in (16,32,48)];initial=idx[:];g=[]
 for x in op[a:b]:
  x=int(x);n=(x&48)//16
  assert x in(33,34,49)
  if n==2:g.append([x,int(cols[5][idx[1]]),int(cols[6][idx[1]])])
  elif n==3:g.append([x,int(cols[2][idx[2]]),int(cols[3][idx[2]]),int(cols[4][idx[2]])])
  else:raise ValueError(x)
  idx[n-1]+=1
 return g,initial,idx

def synth(g,seed,policy="depth"):
 first=g[:12];last=g[-12:];middle=g[12:-12]
 assert all(o[0]==49 for o in first+last)and all(o[0]in(33,34)for o in middle)
 sel=first[0][1];S=[x[2]for x in first];A=[x[3]for x in first];B=[x[3]for x in last]
 assert all(x[1]==sel for x in first+last)and [x[2]for x in last]==S and len(set([sel]+S+A+B))==37
 assert set(q for op,*qs in middle for q in qs)<=set(S)
 rows={q:1<<i for i,q in enumerate(S)}
 for o,a,b in middle:
  if o==33:rows[b]^=rows[a]
  else:rows[a],rows[b]=rows[b],rows[a]
 M=[rows[q]for q in S];assert len({coeff(M)(1<<i)for i in range(12)})==12
 bridge,info=build_bridge(M,seed);colored,D=colored_bridge(M)
 if policy=="depth":bridge=colored;info.update(policy="bipartite-edge-colored",colored_layers=D,best_cx=len(bridge))
 regs=A+B;bridge=[[o,regs[a],regs[b]]for o,a,b in bridge]
 candidate=bridge+first+bridge[::-1]+middle
 ids=sorted(set([sel]+S+A+B));target=anz(g,ids);assert anz(candidate,ids)==target
 omissions=sum(anz(candidate[:i]+candidate[i+1:],ids)!=target for i in range(len(candidate)));assert omissions==len(candidate)
 # Both inverses exactly equal as well.
 assert anz(candidate[::-1],ids)==anz(g[::-1],ids)
 def ct(z):return dict(ops=len(z),ccx=sum(x[0]==49 for x in z),cx=sum(x[0]==33 for x in z),swap=sum(x[0]==34 for x in z),wire_depth=local_depth(z))
 receipt=dict(selector=sel,source=S,target_a=A,target_b=B,local_wires=ids,source_linear_matrix=M,rank=12,bridge=info,old=ct(g),candidate=ct(candidate),all_dirty_states_exact=1<<37,omission_controls_rejected=omissions,old_gates=g,candidate_gates=candidate)
 assert receipt['old']['ccx']==24 and receipt['candidate']['ccx']==12
 return candidate,receipt

def build(label,output,policy="depth"):
 src=P.parent/'assets'/f'{label}.kmb';assert sha(src)==PINS[label];output=Path(output);reps={k:[]for k in range(1,8)};rows=[]
 with src.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
  rend,sec=sections(mm);op=getarr(mm,sec,1);cols={k:getarr(mm,sec,k)for k in range(2,8)}
  for i,(a,b)in enumerate(WINDOWS):
   old,start,end=get_window(op,cols,a,b);new,rec=synth(old,3107314150+i,policy);rec.update(start=a,end=b);rows.append(rec)
   by={k:[]for k in range(1,8)}
   for o,*q in new:
    by[1].append(o)
    for k,j in zip((5,6)if o in(33,34)else(2,3,4),q):by[k].append(j)
   reps[1].append((a,b,bytes(by[1])))
   for k in (2,3,4,5,6):
    z=2 if k<=4 else 1;reps[k].append((start[z],end[z],struct.pack('<%dI'%len(by[k]),*by[k])))
  delta={k:sum(len(v)//(1 if k==1 else 4)-(b-a)for a,b,v in ee)for k,ee in reps.items()}
  assert delta[2]==delta[3]==delta[4]==-24 and delta[5]==delta[6] and delta[1]==delta[2]+delta[5]
  hdr=bytearray(mm[:104]);before=list(struct.unpack_from('<9Q',hdr,32));after=before[:];after[0]+=delta[1];after[1]+=delta[2];after[2]+=delta[5];struct.pack_into('<9Q',hdr,32,*after)
  def chunks(k):
   off,n=sec[k];stride=1 if k==1 else 4;pos=0
   for a,b,v in reps.get(k,[]):
    assert pos<=a<b
    for j in range(off+stride*pos,off+stride*a,4<<20):yield mm[j:min(j+(4<<20),off+stride*a)]
    yield v;pos=b
   for j in range(off+stride*pos,off+n,4<<20):yield mm[j:min(j+(4<<20),off+n)]
  with output.open('wb')as o:
   o.write(hdr);o.write(mm[104:rend])
   for k,(off,n)in sorted(sec.items()):
    stride=1 if k==1 else 4;newn=n+stride*delta.get(k,0);o.write(struct.pack('<QQ',k,newn));w=0
    for chunk in chunks(k):o.write(chunk);w+=len(chunk)
    assert w==newn
  with output.open('rb')as o:
   assert o.read(104)==hdr and o.read(rend-104)==mm[104:rend]
   for k,(off,n)in sorted(sec.items()):
    stride=1 if k==1 else 4;newn=n+stride*delta.get(k,0);assert struct.unpack('<QQ',o.read(16))==(k,newn)
    for chunk in chunks(k):assert o.read(len(chunk))==chunk
   assert o.read()==b''
  del op,cols
 result=dict(passed=True,source_sha256=PINS[label],candidate_sha256=sha(output),source_label=label,width=889,header_before=before,header_after=after,delta=delta,all_other_columns_preserved=True,byte_readback=True,proof_scope='arbitrary 37 local dirty qubits exact Boolean ANF and inverse, source phase unchanged: no phase gate in either replaced interval.',windows=rows)
 (P/f'{label}-common-rank-{policy}-receipt.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in result.items()if k!='windows'},flush=True);return result
if __name__=='__main__':build(sys.argv[1],sys.argv[2],sys.argv[3]if len(sys.argv)>3 else 'depth')
