"""One exact non-identical-selector rank-one share across 4,154 native instructions.
Uses a matched source/target basis change, no extra qubit and arbitrary dirty state.
"""
from synth_common import *
CROSS_START=44679458;CROSS_END=44683612;GROUP_START=44683588

def get_all(op,cols,a,b):
 idx=[int(np.count_nonzero((op[:a]&48)==j))for j in (16,32,48)];initial=idx[:];g=[]
 for x in op[a:b]:
  x=int(x);n=(x&48)//16;ks={1:(7,),2:(5,6),3:(2,3,4)}[n];assert x in(17,33,34,49)
  g.append([x]+[int(cols[k][idx[n-1]])for k in ks]);idx[n-1]+=1
 return g,initial,idx

def anf(gs,ids):
 dm={q:i for i,q in enumerate(ids)};x=[{1<<i}for i in range(len(ids))]
 for op,*q in gs:
  q=[dm[z]for z in q]
  if op==17:x[q[0]]^={0}
  elif op==33:x[q[1]]^=x[q[0]]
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

def cross_synth(g):
 assert g[0]==[49,0,24,840] and g[-24:]==[[49,878,j,840+j]for j in range(24)]
 middle=g[1:-24];ids=sorted({q for o,*qs in g for q in qs});N=len(ids);dm={q:i for i,q in enumerate(ids)};row={q:1<<dm[q]for q in ids};col=row.copy()
 for o,*q in middle:
  if o==33:x,y=q;row[y]^=row[x];col[x]^=col[y]
  elif o==34:x,y=q;row[x],row[y]=row[y],row[x];col[x],col[y]=col[y],col[x]
  elif o==17:row[q[0]]^=1<<N
  elif o==49:pass
  else:raise ValueError(o)
 S=list(range(24));T=list(range(840,864));p=coeff([row[i]for i in S])(1<<dm[0]);v=coeff([col[i]for i in T])(1<<dm[840]);assert (p&v).bit_count()%2==1 and row[878]==1<<dm[878]
 tag=coeff([row[i]for i in ids]+[1<<N])(1<<dm[24]);extra=[(ids+[None])[i]for i in piv(tag)];assert not(set(extra)&(set(S+T)|{878,None}))
 pivot=next(piv(p&v));Pops=[(i,pivot)for i in piv(p)if i!=pivot]+[(pivot,i)for i in piv(v)if i!=pivot]
 M=[1<<i for i in range(24)];v0=v
 for a,b in Pops:M[b]^=M[a];v0^=((v0>>a)&1)<<b
 assert M[pivot]==p and v0==1<<pivot
 pre=[[33,S[a],S[b]]for a,b in Pops]+[[33,T[a],T[b]]for a,b in Pops]
 selector=[[33,q,878]for q in extra];group=[]
 for j in range(24):
  if j==pivot:group+=selector+[[49,878,S[j],T[j]]]+selector[::-1]
  else:group.append([49,878,S[j],T[j]])
 new=middle+pre+group+pre[::-1];assert anf(g,ids)==anf(new,ids)
 assert anf(g[::-1],ids)==anf(new[::-1],ids)
 # Negative controls: every omitted new prep/copy gate at the rewritten group
 # is fatal. The 4k-op unchanged prefix is verified by complete exact ANF.
 target=anf(g,ids);start=len(middle);tested=0
 for j in range(start,len(new)):
  assert anf(new[:j]+new[j+1:],ids)!=target,j;tested+=1
 return new,dict(old_gates=g,candidate_gates=new,physical_wires=ids,local_wires=N,old_terms=25,new_terms=24,unchanged_intermediate_ops=len(middle),control_p=p,target_v=v,pivot=pivot,extra_control_physical=extra,basis_ops=Pops,all_dirty_assignments_exact=2**N,negative_controls=tested,old=dict(ops=len(g),ccx=sum(x[0]==49 for x in g),cx=sum(x[0]==33 for x in g),swap=sum(x[0]==34 for x in g)),candidate=dict(ops=len(new),ccx=sum(x[0]==49 for x in new),cx=sum(x[0]==33 for x in new),swap=sum(x[0]==34 for x in new)))

def build_combined(label,output):
 src=P.parent/'assets'/f'{label}.kmb';assert sha(src)==PINS[label];output=Path(output);reps={k:[]for k in range(1,8)};rows=[]
 with src.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
  rend,sec=sections(mm);op=getarr(mm,sec,1);cols={k:getarr(mm,sec,k)for k in range(2,8)}
  for i,(a,b)in enumerate(WINDOWS+[(CROSS_START,CROSS_END)]):
   old,start,end=get_all(op,cols,a,b)
   if i<2:new,rec=synth(old,3107314150+i,'cx')
   else:new,rec=cross_synth(old)
   rec.update(start=a,end=b);rows.append(rec);by={k:[]for k in range(1,8)}
   for o,*q in new:
    by[1].append(o)
    for k,j in zip({17:(7,),33:(5,6),34:(5,6),49:(2,3,4)}[o],q):by[k].append(j)
   reps[1].append((a,b,bytes(by[1])))
   for k in (2,3,4,5,6,7):
    z=2 if k<=4 else 1 if k<=6 else 0
    if start[z]==end[z]:assert not by[k];continue
    reps[k].append((start[z],end[z],struct.pack('<%dI'%len(by[k]),*by[k])))
  delta={k:sum(len(v)//(1 if k==1 else 4)-(b-a)for a,b,v in ee)for k,ee in reps.items()};assert delta[2]==delta[3]==delta[4]==-25 and delta[5]==delta[6] and delta[7]==0 and delta[1]==delta[2]+delta[5]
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
 result=dict(passed=True,source_sha256=PINS[label],candidate_sha256=sha(output),source_label=label,width=889,header_before=before,header_after=after,delta=delta,all_other_columns_preserved=True,byte_readback=True,proof_scope='arbitrary 37/73 dirty qubits exact Boolean ANF and inverse, source phase unchanged: no phase gate in replaced intervals.',windows=rows)
 (P/f'{label}-common-rank-cross-receipt.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in result.items()if k!='windows'},flush=True);return result
if __name__=='__main__':build_combined(sys.argv[1],sys.argv[2])
