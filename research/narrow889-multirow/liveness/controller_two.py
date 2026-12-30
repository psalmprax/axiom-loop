"""Reversible packed-tag degree/target/gap/active controller.
The 21 scratch wires and 2 output bits are counted explicitly. Input pair
(tag, marker0, marker2) uses existing packed head bits and existing tag.
No measurement, no hidden clean helper, exact dirty-borrowed MCX.
"""
import json,sys,time,itertools,random,hashlib
from pathlib import Path
import numpy as np
P=Path(__file__).parent
sys.path.insert(0,str(P/'contest/kickmix'))
import kickmix as km
class G:
 def __init__(self):self.ops=[]
 def x(self,a):self.ops.append(('X',a))
 def cx(self,a,b):self.ops.append(('CX',a,b))
 def ccx(self,a,b,c):self.ops.append(('CCX',a,b,c))
 def mcx(self,c,t,h):
  c=list(c);assert t not in c and h not in c and h!=t and len(set(c))==len(c)
  if not c:self.x(t)
  elif len(c)==1:self.cx(c[0],t)
  elif len(c)==2:self.ccx(c[0],c[1],t)
  else:
   n=len(c);d=[h]+[q for q in range(self.width)if q not in c and q not in (t,h)]
   d=d[:n-2];assert len(d)==n-2
   chain=[(c[0],c[1],d[0])]+[(c[i+2],d[i],d[i+1])for i in range(n-3)]
   # First cancel dirty-prefix terms with the initial ladder gate absent.
   for q in chain[1:]:self.ccx(*q)
   self.ccx(c[-1],d[-1],t)
   for q in reversed(chain[1:]):self.ccx(*q)
   # Full ladder adds exactly the desired product; restore all borrowed bits.
   for q in chain:self.ccx(*q)
   self.ccx(c[-1],d[-1],t)
   for q in reversed(chain):self.ccx(*q)

 def inverse(self,start):
  self.ops.extend(reversed(self.ops[start:].copy()))
 def inc(self,q,c,h):
  for i in reversed(range(len(q))):self.mcx(list(c)+q[:i],q[i],h)
 def dec(self,q,c,h):
  for i in range(len(q)):self.mcx(list(c)+q[:i],q[i],h)
 def toggle_le(self,q,t,b,h):
  # Disjoint prefix predicates for x<=constant. Negative controls exact X sandwiches.
  if b<0:return
  if b>=(1<<len(q))-1:self.x(t);return
  def pattern(ps):
   zeros=[w for w,v in ps if not v]
   for w in zeros:self.x(w)
   self.mcx([w for w,v in ps],t,h)
   for w in reversed(zeros):self.x(w)
  pref=[]
  for j in reversed(range(len(q))):
   bit=(b>>j)&1
   if bit:pattern(pref+[(q[j],0)])
   pref.append((q[j],bit))
  pattern(pref)
 def nonzero(self,q,t,h):
  self.x(t);self.toggle_le(q,t,0,h)
 def add(self,target,source,shift,h):
  for j,c in enumerate(source):
   if j+shift<len(target):self.inc(target[j+shift:],[c],h)
 def const_sub(self,q,k,h):
  for j in range(len(q)):
   if k>>j&1:self.dec(q[j:],[],h)

def make(k):
 ctr=[];n=0
 for i in range(0,k-1,2):ctr.extend([[n,n+1],[n,n+2]]);n+=3
 if k%2:ctr.append([n]);n+=1
 inputn=n
 F=list(range(n,n+7));n+=7;H=list(range(n,n+6));n+=6;C=list(range(n,n+6));n+=6
 flag=n;n+=1;borrow=n;n+=1;outputs=list(range(n,n+2));n+=2
 g=G();g.width=n;start=len(g.ops)
 # Binary search C=-L. For candidate T=C_high+2^j, signed prefix
 # S_i=2*F_i-i <= -T iff F_i + floor(T/2) <= floor(i/2)
 # minus1 when T odd and i even. C_j is not read during this scan.
 for j in reversed(range(6)):
  prefix=len(g.ops)
  for bit in range(j+1,6):g.inc(F[bit-1:],[C[bit]],borrow)
  if j>0:g.inc(F[j-1:],[],borrow)
  for i,ctrl in enumerate(ctr,1):
   g.inc(F,ctrl,borrow)
   b=i//2-int(j==0 and i%2==0)
   if b>=0:
    g.toggle_le(F,flag,b,borrow);g.inc(H,[flag],borrow);g.toggle_le(F,flag,b,borrow)
  close=len(g.ops)
  g.nonzero(H,C[j],borrow)
  g.ops.extend(reversed(g.ops[prefix:close].copy()))
 # Work H = 2F_k + C - k (mod 64); exact within [0,34].
 for ctrl in ctr:g.inc(F,ctrl,borrow)
 g.add(H,F[:6],1,borrow);g.add(H,C,0,borrow);g.const_sub(H,k,borrow)
 close=len(g.ops)
 g.toggle_le(H,outputs[1],34-k,borrow);g.toggle_le(H,outputs[1],0,borrow)
 if k%2==0:g.toggle_le(H,outputs[0],0,borrow)
 g.toggle_le(H,flag,34-k,borrow);g.ccx(C[0],flag,outputs[0]);g.toggle_le(H,flag,34-k,borrow)
 g.ops.extend(reversed(g.ops[start:close].copy()))
 return g,n,inputn,outputs,ctr

def state(history):
 # Independent original signed bound recurrence, no threshold-min logic.
 a,b=34,35
 for f in history:
  target=0 if a>b else 1
  if f:target^=1
  if target==0:a-=2
  else:b-=2
 d=a-b;m=(abs(d)-1)//2
 active=m<=34-len(history);gap=m==0
 return ((active and (gap or d>0)), (active and not gap)),m

def test(k,shots=256):
 g,n,inputn,outputs,ctrl=make(k)
 rng=np.random.default_rng(692301+k)
 if k<=8:
  histories=((np.arange(1<<k,dtype=np.int64)[None,:]>>np.arange(k)[:,None])&1).astype(bool)
 else:histories=rng.integers(0,2,size=(k,shots),dtype=np.int8).astype(bool)
 shots=histories.shape[1];inp=np.zeros((inputn,shots),bool)
 at=0
 for i in range(0,k-1,2):
  f0,f1=histories[i],histories[i+1];tag=f0|f1
  inp[at]=tag;inp[at+1]=np.where(tag,f0,rng.integers(0,2,shots));inp[at+2]=np.where(tag,f1,rng.integers(0,2,shots));at+=3
 if k%2:inp[at]=histories[-1]
 expect=np.array([state(list(histories[:,j]))[0]for j in range(shots)],bool).T
 # Dirty output controls check XOR semantics and borrowed helper restoration.
 mask=rng.integers(0,2,(2,shots),dtype=np.int8).astype(bool)
 init=np.zeros((n,shots),bool);init[:inputn]=inp;init[inputn+20]=rng.integers(0,2,shots).astype(bool);init[outputs]=mask
 target=init.copy();target[outputs]^=expect
 lines=[f'APPEND_TO_REGISTER q{i} r0'for i in range(n)]+['REGISTER r0 "data"']
 lines.extend(op+' '+' '.join(f'q{i}'for i in q)for op,*q in g.ops)
 # Signed phase sentinel after output decode.
 probe=rng.integers(0,2,n,dtype=np.int8).astype(bool);lines.extend(f'Z q{i}'for i,on in enumerate(probe)if on)
 c=km.Circuit('\n'.join(lines)+'\n');sim=km.Simulator(batch_size=shots,seed=692302+k,counting_operations=True);sim.use_same_registers_as(c)
 Q=km.array([km.q(i)for i in range(n)]);sim.write_across_shots(Q,init)
 t=time.monotonic();sim.do(c)
 out=sim.read_across_shots(Q);phase=sim.read_phase_flipped_across_shots()
 assert np.array_equal(out,target),('value',k,np.where(out!=target))
 assert np.array_equal(phase.reshape(-1),np.bitwise_xor.reduce(target[probe],axis=0)),('phase',k)
 r={'prefix':k,'shots':shots,'input_tag_marker_wires':inputn,'workspace_including_outputs':n-inputn,'temporary_bits':n-inputn-2,'persistent_control_bits':2,'instructions':len(g.ops),'static_T':int(c.operation_statistics().num_toffoli_like),'native_seconds':time.monotonic()-t,'all_controls_exact':True,'all_packed_history_and_dirty_borrow_restored':True,'signed_phase_exact':True,'packed_zero_tag_dirty_markers':int(sum((~inp[3*j]).sum()for j in range(k//2)))}
 print(r,flush=True)
 if k==34:
  # Source is reproducible; save compact generated exact native component.
  c.to_file(str(P/'controller-two34.kmb'),format='kmb')
  r['sha256']=hashlib.file_digest((P/'controller-two34.kmb').open('rb'),'sha256').hexdigest()
 return r
if __name__=='__main__':
 rows=[test(k)for k in (0,1,2,4,8,16,24,34)]
 (P/'controller-two-receipt.json').write_text(json.dumps({'cases':rows,'total_signed_shots':sum(x['shots']for x in rows),'scope':'read-only packed head tag/marker controller, not full decoder; excludes retained control allocation during arithmetic'},indent=2))
