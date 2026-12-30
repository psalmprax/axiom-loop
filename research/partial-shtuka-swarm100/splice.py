"""Standalone strict exact native KMB splicer; actual source windows and complete ANF verified before writing."""
import argparse,sys,json,struct
from collections import Counter
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tensor-refeed/native'))
from verify_tensor17 import K,poly,sha,compare_bytes
def metric(g):
 c=Counter(x[0]for x in g)
 return c[49],len(g),c[33]+3*c[34]
def pack(g):
 out={k:[]for k in range(1,8)}
 for e in g:
  op,*w=e
  out[1].append(op)
  for k,q in zip({17:[7],33:[5,6],34:[5,6],49:[2,3,4]}[op],w):out[k].append(q)
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('dest',type=Path);p.add_argument('plan',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
 A=K(a.source);h=sha(a.source);plan=json.loads(a.plan.read_text());assert h==plan['source_sha256'];wins=sorted(plan['wins'],key=lambda x:x['start']);assert wins and all(x['end']<=y['start']for x,y in zip(wins,wins[1:]));assert not a.dest.exists()
 bounds=[0,len(A.op)]+[p for w in wins for p in (w['start'],w['end'])];rank=A.rank(bounds);evals=[];events={k:[]for k in range(1,8)};delta=0
 for w in wins:
  s,e=w['start'],w['end'];assert 0<=s<e<=len(A.op)
  old=A.literal(s,e,rank);new=w['ops'];m0,m1=metric(old),metric(new);assert m1[0]<=m0[0] and m1[1]<m0[1] and m1[2]<=m0[2]
  assert all(q>=0 and q<A.nq for g in new for q in g[1:]);assert all(len(g[1:])==len(set(g[1:]))for g in new)
  ids=sorted({q for g in old+new for q in g[1:]});P,mx,dx=poly(old,ids);Q,my,dy=poly(new,ids);assert P==Q
  aa,bb=pack(old),pack(new)
  for k in events:
   x,y=map(int,(rank[s][k],rank[e][k]));assert y-x==len(aa[k]);events[k].append((x,y,bb[k]))
  evals.append(dict(old=[s,e],new=[s+delta,s+delta+len(new)],old_metric=m0,new_metric=m1,anf_equal=True,physical_wires=len(ids),max_terms=[mx,my],max_degree=[dx,dy]));delta+=len(new)-(e-s)
 change={k:sum(len(v)-(y-x)for x,y,v in ev)for k,ev in events.items()}
 counts=list(A.counts)
 for i,k in enumerate((1,2,5,7)):counts[i]+=change[k]
 head=bytearray(A.h);struct.pack_into('<9Q',head,32,*counts)
 def stream(k):
  off,n=A.sec[k];size=1 if k==1 or k>=10 else 4
  with a.source.open('rb') as f:
   def copy(x,y):
    f.seek(off+size*x);remaining=size*(y-x)
    while remaining:
     z=f.read(min(remaining,4<<20));assert z;remaining-=len(z);yield z
   pos=0
   for x,y,v in events.get(k,[]):
    assert x>=pos
    yield from copy(pos,x)
    yield bytes(v)if k==1 else np.asarray(v,dtype='<u4').tobytes()
    pos=y
   yield from copy(pos,n//size)
 with a.source.open('rb') as f,a.dest.open('xb') as g:
  g.write(head);f.seek(104);g.write(f.read(A.regend-104))
  for k,(off,n) in sorted(A.sec.items()):
   size=1 if k==1 or k>=10 else 4;newn=n+size*change.get(k,0)
   g.write(struct.pack('<QQ',k,newn));w=0
   for b in stream(k):g.write(b);w+=len(b)
   assert w==newn
 B=K(a.dest);assert B.h==head and B.regs==A.regs and B.regend==A.regend
 with a.source.open('rb')as f,a.dest.open('rb')as g:
  compare_bytes(f,g,104,104,A.regend-104)
  for k in sorted(B.sec):
   g.seek(B.sec[k][0]);n=0
   for b in stream(k):assert b==g.read(len(b));n+=len(b)
   assert n==B.sec[k][1]
 r={'source_sha256':h,'candidate_sha256':sha(a.dest),'source_ops':len(A.op),'candidate_ops':len(B.op),'qubits':A.nq,'bits':A.nb,'saved_ops':-delta,'removed_t':-change[2],'verified_windows':len(evals),'exact_dirty_input_anf_and_full_byte_readback':True,'registers_and_all_classical_guard_columns_unchanged':True,'windows':evals}
 a.receipt.write_text(json.dumps(r,indent=2,default=int)+'\n');print({k:v for k,v in r.items()if k!='windows'},flush=True)
if __name__=='__main__':main()
