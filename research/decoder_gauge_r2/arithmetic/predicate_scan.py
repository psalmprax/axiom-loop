import mmap,struct,collections,sys,numpy as np,json
from pathlib import Path
p=Path(sys.argv[1]);f=p.open('rb');mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
rn=struct.unpack_from('<I',mm,28)[0];o=104
for _ in range(rn):t,n=struct.unpack_from('<QQ',mm,o);o+=16+n
sec={}
while o<len(mm):t,n=struct.unpack_from('<QQ',mm,o);sec[t]=(o+16,n);o+=16+n
op=np.frombuffer(mm,dtype=np.uint8,count=sec[1][1],offset=sec[1][0]);qs={j:np.frombuffer(mm,dtype='<u4',offset=sec[j][0],count=sec[j][1]//4)for j in range(2,8)}
T=np.flatnonzero((op&127)==49);print('ccx count',len(T),flush=True)
# group runs where every opcode is X, CX, SWAP, CCX, but restrict with CCX connectivity and no cross-conditional op.
# Group contiguous CCX/X run to detect direct AND ladders and conditional predicates.
allowed=np.isin(op,[17,49]); g=np.flatnonzero(allowed[1:]!=allowed[:-1])+1; starts=np.r_[0,g];ends=np.r_[g,len(op)];runs=[(int(a),int(b))for a,b in zip(starts,ends)if allowed[a]and b-a>=3];print('runs',len(runs),flush=True)
# map operand pointer by rank over entire op 161m arrays incrementally; only for requested scan windows
sel=[(a,b)for a,b in runs if np.count_nonzero(op[a:b]==49)>=2 and np.count_nonzero(op[a:b]==17)>=1]
print('selected CCX+X',len(sel),flush=True)
last=0;cnt=[0,0,0];patterns=collections.defaultdict(list)
for a,b in sel:
 v=op[last:a];cnt=[c+int(np.count_nonzero(v&48==k))for c,k in zip(cnt,[48,32,16])];last=a
 q={};ops=[];n=0
 for k in range(a,b):
  ar=op[k]&48;j={48:0,32:1,16:2}[ar];r=cnt[j];regs=[int(qs[l][r])for l in (range(2,5)if ar==48 else range(5,7)if ar==32 else [7])];cnt[j]+=1;last+=1
  # first seen canonical register renaming
  a0=[]
  for w in regs:
   if w not in q:q[w]=len(q)
   a0.append(q[w])
  ops.append((int(op[k]),tuple(a0)))
 if len(q)<=18:patterns[tuple(ops)].append((a,b,tuple(q)))
print('patterns',len(patterns),flush=True)
rows=[]
for pat,r in sorted(patterns.items(),key=lambda x:-len(x[1]))[:100]:
 rows.append({'count':len(r),'pattern':pat,'examples':r});print(len(r),pat[:30],r[0],flush=True)
json.dump({'patterns':rows},open(sys.argv[2],'w'),indent=2)
