"""AXIOM-NEXUS R4: phase-paid HMR pebbling for the 887Q terminal point query.

Use an archived, hash-pinned R2 selected terminal component, then evaluate one
homogeneous rational pair in-place, exactly reverse, and restore the old seam.
This is a root-membership diagnostic phase, NOT amplitude recovery or full scan.
"""
from pathlib import Path
import argparse, hashlib, json, mmap, struct, tempfile, zipfile, collections
import numpy as np
import sys,subprocess
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('assets',type=Path)
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args()
A=args.assets.resolve();OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={
 'components/trillion2-native/endpoint-borrowed32-forward.kmb':'7f9cd2f4eb130322da63b83e538c23ebbb70c2ecbe1c6aa19a97feaae60f76c5',
 'components/trillion2-native/endpoint-normalize63-forward.kmb':'82887870d667b4de683533a663b86adfbaf4ec16c1e1dbd5960c5e25720c6d1a',
 'components/trillion2-native/endpoint-borrowed32-reverse.kmb':'26dc25fae21141997409fe3b99ed417916ba81700c3b06ec2b440e4e33fe6846',
 'r3/private-r3-fixed/study-artifacts/quantum_r3/point-4-roundtrip.kmb':'5ebeb4816a291c245b04449bd2001a6c18e13271da7dab89dd5123d50c270dc0',
 'r3/private-r3-fixed/study-artifacts/quantum_r3/point-3238-roundtrip.kmb':'a04ddd5b70820c5c0d6281cf5f514666152b0e0fcd087d3fd02c94c619250f43',
 'r3/private-r3-fixed/study-artifacts/quantum_r3/point-1-roundtrip.kmb':'7221cf47d07db33d4f31fe935b11db677b7853a3dc6441f9112151794aa8751f',
 'r3/private-r3-fixed/study-artifacts/quantum_r3/point-0-roundtrip.kmb':'41529f369a7da49d99420818e7c5b6e2f270695440a9c28eedc6756a2f007428',
 'contest/contest/verifiers/dqi/dqi_reference_circuit.py':'2b8e1b80a806157c333a7e308eaf2499ee09de499efbc05875202c327959959e',
 'contest/contest/verifiers/dqi/__init__.py':'01c870aa9763f4e4357fc6654bff1d3296cec995bd0943f87b4a48946ada5b40',
 'contest/contest/kickmix/kickmix.so':'c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e',
 'f1cost52.kmb':'2279b0f8f7162783ef23529f09a835bb1938127480e743aaea6164a151b36060',
 'narrow/narrow-delivery/chart/frozen.npz':'feda2c581a0443f4f2de2c90d53dd388b817c8331fe3a4351dfff9f56766b523',
 'narrow/narrow-delivery/chart/frozen.json':'cc30821066852111ff5c56c7a66b4cb784a7f01fccfb890b4067063c138ae09c',
 'strict-native-fixture-receipt.json':'acb4e7f4a2fd032aa3ddd5a09fcce1601c5fddd99ad321dbc19c3fef2ee50b5d',
 'components/trillion2-native/arithmetic.zip':'869207572b3642d1df11ec37077d50a07945224d715c211e7c9a280426b38978',
 'contest/contest/verifiers/dqi/verify_submission_dqi.py':'f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65',
 'r2/native-component/joint887-full-selector-forward.kmb':'51456dd38ff9d47b35c15e39de6f04b01b8af6f6aece3724e4ca166142590f8d',
 'r2/native-component/joint887-full-selector-roundtrip.kmb':'912dd04d09fa6ed7f0c58d9f67ab6384e2bf961140e4109a4be11cc6720824bc'
}
for p,d in pins.items():
 if sha(A/p)!=d:raise ValueError(f'Artifact hash mismatch: {p}')
sys.path[:0]=[str(A/'contest/contest/kickmix'),str(A/'contest/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
F=km.GF2Field(12)
assert sha(km.__file__)==pins['contest/contest/kickmix/kickmix.so']
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
proc=subprocess.run([sys.executable,str(Path(__file__).with_name('prove_endpoint.py')),str(A),str(OUT/'endpoint-anf-receipt.json')],capture_output=True,check=True)
(OUT/'endpoint-anf.log').write_bytes(proc.stdout+proc.stderr)
assert json.loads((OUT/'endpoint-anf-receipt.json').read_text())['bit_checks']==1536
proc=subprocess.run([sys.executable,str(Path(__file__).with_name('prove_normalizer.py')),str(A),str(OUT/'normalizer-basis-receipt.json')],capture_output=True,check=True)
(OUT/'normalizer-basis.log').write_bytes(proc.stdout+proc.stderr)
assert json.loads((OUT/'normalizer-basis-receipt.json').read_text())['lanes']==53248
def ops(c):
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'c.kmx';c.to_file(str(p))
  return [x for x in p.read_text().splitlines() if not x.startswith(('APPEND_TO_REGISTER','REGISTER'))]
mid=km.Circuit.from_file(str(A/'r2/native-component/joint887-full-selector-forward.kmb'),format='kmb')
roundtrip=km.Circuit.from_file(str(A/'r2/native-component/joint887-full-selector-roundtrip.kmb'),format='kmb')
forward=ops(mid);whole=ops(roundtrip)
probe=[f'CZ q883 q{x}' for x in (768,773,804,809,828,834,780,785)]
assert whole[:len(forward)]==forward and whole[len(forward):len(forward)+8]==probe
reverse=whole[len(forward)+8:]
# Construct exact linear maps with no extra workspace. Row-reduction gates
# are reversed to implement M. All matrix ranks are verified by elimination.
def linear(w,cols):
 n=len(w);rows=[sum(((cols[j]>>i)&1)<<j for j in range(n)) for i in range(n)];undo=[]
 for i in range(n):
  if not (rows[i]>>i)&1:
   j=next(j for j in range(i+1,n) if rows[j]>>i&1)
   for a,b in [(i,j),(j,i),(i,j)]:rows[b]^=rows[a];undo.append((a,b))
  for j in range(n):
   if i!=j and rows[j]>>i&1:rows[j]^=rows[i];undo.append((i,j))
 assert rows==[1<<i for i in range(n)]
 return [f'CX q{w[a]} q{w[b]}' for a,b in reversed(undo)]
def scale(w,c):
 assert c!=0
 return linear(w,[F.mul(c,1<<i) for i in range(12)])
def add_scaled(a,b,c):
 return [f'CX q{qa} q{qb}' for i,qa in enumerate(a) for j,qb in enumerate(b) if F.mul(c,1<<i)>>j&1]
with zipfile.ZipFile(A/'components/trillion2-native/arithmetic.zip') as ar:
 terms=[tuple(map(int,l.split())) for l in ar.read('arithmetic/field42.txt').decode().splitlines() if l.strip()]
assert len(terms)==42
# Independent scalar polynomial field implementation used below, distinct
# from the simulator implementation and tensor tables.
def gf(a,b):
 z=0
 while b:
  if b&1:z^=a
  b>>=1; a<<=1
  if a&4096:a^=0x1053
 return z
def powgf(a,n):
 y=1
 while n:
  if n&1:y=gf(y,a)
  a=gf(a,a);n>>=1
 return y
for i in range(12):
 for j in range(12):
  r=0
  for a,b,w in terms:
   if (a>>i)&(b>>j)&1:r^=w
  assert r==gf(1<<i,1<<j)==F.mul(1<<i,1<<j)
def parity_frame(w,mask):
 ids=[q for i,q in enumerate(w) if mask>>i&1];p=ids[0]
 return p,[f'CX q{q} q{p}' for q in ids[1:]]
def product_into(a,b,t):
 assert not(set(a)&set(b) or set(a)&set(t) or set(b)&set(t))
 gates=[]
 for ma,mb,mt in terms:
  pa,ga=parity_frame(a,ma);pb,gb=parity_frame(b,mb)
  ids=[q for i,q in enumerate(t) if mt>>i&1];pt=ids[0];gt=[f'CX q{pt} q{q}' for q in ids[1:]]
  gates+=ga+gb+gt+[f'CCX q{pa} q{pb} q{pt}']+gt[::-1]+gb[::-1]+ga[::-1]
 return gates
def dirty_mcx(C,t,dirty):
 d=dirty[:len(C)-2]
 chain=[f'CCX q{C[0]} q{C[1]} q{d[0]}']+[f'CCX q{C[i+2]} q{d[i]} q{d[i+1]}' for i in range(len(C)-3)]
 root=f'CCX q{C[-1]} q{d[-1]} q{t}'
 return chain[1:]+[root]+chain[1:][::-1]+chain+[root]+chain[::-1]
# Measurement-assisted exact AND chain. HMR uncomputation requires the
# two input controls remain available; conditional CZ repays the phase.
# At most p helper nodes live. The earliest r=n-2-p are retired while
# the deepest prefix survives; recreate them after the root.
M_BIT=roundtrip.num_bits+32
def hmr_chain(C,helpers,root_gate,bit=M_BIT,fail_payment=False):
 n=len(C);p=min(len(helpers),n-2);r=n-2-p
 assert 0<=r<=p-1
 A=helpers[:p];g=[];live={}
 def compute(i,target):
  a=C[0] if i==0 else live[i-1];b=C[i+1]
  assert target not in live.values() and target not in C
  live[i]=target;g.append(f'CCX q{a} q{b} q{target}')
 def erase(i):
  a=C[0] if i==0 else live[i-1];b=C[i+1];target=live.pop(i)
  g.append(f'HMR q{target} b{bit}')
  g.append(f'CZ q{a} q{b} if b{bit}')
 for i in range(p):compute(i,A[i])
 for i in reversed(range(r)):erase(i)
 for j in range(r):compute(p+j,A[j])
 g.append(root_gate(live[n-3],C[-1]))
 for i in reversed(range(p,n-2)):erase(i)
 for i in range(r):compute(i,A[i])
 for i in reversed(range(p)):erase(i)
 assert not live
 if fail_payment:
  # Retain exact value behavior, drop final two-control phase repayment.
  assert g[-1].startswith('CZ ') and ' if b' in g[-1];g.pop()
 return g

def old_unit(start,t):
 q=list(range(start,start+12));a=list(range(865,875));g=[f'X q{x}' for x in q]
 chain=[f'CCX q{q[0]} q{q[1]} q{a[0]}']+[f'CCX q{a[i-1]} q{q[i+1]} q{a[i]}' for i in range(1,10)]
 return g+chain+[f'CCX q{a[-1]} q{q[-1]} q{t}']+chain[::-1]+g+[f'X q{t}']

def new_unit(start,t,fail_payment=False):
 q=list(range(start,start+12));a=list(range(865,875));flips=[f'X q{x}' for x in q]
 return flips+hmr_chain(q,a,lambda x,y:f'CCX q{x} q{y} q{t}',fail_payment=fail_payment)+flips+[f'X q{t}']

def replace_exact(seq,pattern,replacement,expected):
 hit=[];i=0;out=[]
 while i<len(seq):
  if seq[i]==pattern[0] and i+len(pattern)<=len(seq) and seq[i+len(pattern)-1]==pattern[-1] and seq[i:i+len(pattern)]==pattern:
   hit.append(i);out.extend(replacement);i+=len(pattern)
  else:out.append(seq[i]);i+=1
 assert len(hit)==expected,(len(hit),expected,pattern[:3]);return out,hit
# Exact original R2 terminal predicate sequences, not pattern speculation.
# Forward and inverse have the same logical nonzero-XOR, but HMR cannot
# be mechanically reversed; each replacement independently implements it.
orig_forward=forward[:];orig_reverse=reverse[:];splices=[]
for start,t in ((792,885),(816,886)):
 pat=old_unit(start,t);rep=new_unit(start,t)
 for direction in ('forward','reverse'):
  seq=forward if direction=='forward' else reverse
  seq,h=replace_exact(seq,pat,rep,1)
  seq,h2=replace_exact(seq,pat[::-1],rep,1)
  if direction=='forward':forward=seq
  else:reverse=seq
  splices.append({'predicate':'unit','start':start,'direction':direction,'hits':h+h2,'T_removed':20})
lead_controls=list(range(780,792));flips=[f'X q{x}' for x in lead_controls]
old_lead=flips+dirty_mcx(lead_controls,882,list(range(840,850)))+flips+['X q882']
new_lead=flips+hmr_chain(lead_controls,[877,878,879,880,881,883,884,885,886],lambda x,y:f'CCX q{x} q{y} q882')+flips+['X q882']
forward,h=replace_exact(forward,old_lead,new_lead,1);splices.append({'predicate':'D35','direction':'forward','hits':h,'T_removed':28})
reverse,h=replace_exact(reverse,old_lead[::-1],new_lead,1);splices.append({'predicate':'D35','direction':'reverse','hits':h,'T_removed':28})
# Eliminate leading recurrence under proven endpoint B invariant.
# Validate exact occurrence and no replacement of unrelated gates.
n=list(range(865,877));d=list(range(780,792));rec=[f'X q{n[0]}']
for i in reversed(range(32)):
 rec+=product_into(list(range(i*24+12,i*24+24)),d,n);n,d=d,n
assert d==list(range(780,792))
lead_pattern=rec+new_lead+rec[::-1]
forward,h=replace_exact(forward,lead_pattern,[],1);splices.append({'predicate':'D35 redundant under P32-zero+unit','direction':'forward','hits':h,'T_removed':2700})
reverse,h=replace_exact(reverse,lead_pattern,[],1);splices.append({'predicate':'D35 redundant under P32-zero+unit','direction':'reverse','hits':h,'T_removed':2700})
old_select=['CCX q885 q886 q884','CCX q864 q882 q881','CCX q881 q884 q883','CCX q864 q882 q881','CCX q885 q886 q884']
new_select=['CCX q885 q886 q884','CCX q864 q884 q883','CCX q885 q886 q884']
forward,h=replace_exact(forward,old_select,new_select,1);splices.append({'predicate':'selection merge','direction':'forward','hits':h,'T_removed':2})
reverse,h=replace_exact(reverse,old_select[::-1],new_select,1);splices.append({'predicate':'selection merge','direction':'reverse','hits':h,'T_removed':2})
def word_wires(start):return list(range(start,start+12))
H=[2048^gf(2*j,2*j)^(2*j) for j in range(17)]
nodes=[0]+[j for j in range(1,17) for _ in range(2)]
qv=lambda j,x:gf(x,x)^x^H[j]
# 887 physical wires. d0 starts in its R2 coefficient word. n uses just
# one known-zero 12-bit word. At public x the 32 reverse steps are invertible
# because q_i(x) never vanishes; reuse each live P_i0 for P_i(x), restoring it.
def evaluation(x):
 n=word_wires(865);d=word_wires(768)
 gates=[f'X q{q}' for i,q in enumerate(n) if qv(16,x)>>i&1]
 for start,c in [(804,x),(828,gf(x,x)),(780,gf(gf(x,x),x))]:
  gates+=add_scaled(word_wires(start),d,c)
 for i in reversed(range(32)):
  a=word_wires(i*24);b=word_wires(i*24+12)
  t=add_scaled(b,a,x)
  gates+=scale(n,qv(nodes[i],x))+t+product_into(a,d,n)+t[::-1]
  n,d=d,n
 assert n==word_wires(865) and d==word_wires(768)
 return gates,n,d
header=[f'APPEND_TO_REGISTER q{i} r0' for i in range(887)]+['REGISTER r0']
def circuit(gates):return km.Circuit('\n'.join(header+gates))
def phase_point(d,negative=False,fail_payment=False):
 flips=[f'X q{x}' for x in d]
 root=lambda x,y: ('DEBUG_PRINT' if negative else f'CCZ q{x} q{y} q883')
 gates=hmr_chain(d,[877,878,879,880,881,884,885,886],root,fail_payment=fail_payment)
 return flips+[g for g in gates if g!='DEBUG_PRINT']+flips
def word(state,start,lane):return sum(int(state[start+i,lane])<<i for i in range(12))
def eval_host(state,x,i):
 n=qv(16,x);d=word(state,768,i)^gf(x,word(state,804,i))^gf(gf(x,x),word(state,828,i))^gf(gf(gf(x,x),x),word(state,780,i))
 for j in reversed(range(32)):
  p=word(state,24*j,i)^gf(x,word(state,24*j+12,i))
  n,d=d,gf(qv(nodes[j],x),n)^gf(p,d)
 return n,d
def support_host(word_list,x):
 # Lambda(x) and Omega(x) computed by direct product at a point, avoiding
 # the recurrence, any native intermediate, or any inverse.
 z=[(powgf(2,j),e) for j,e in word_list]
 y=[x^a for a,_ in z]
 d=1
 for b in y:d=gf(d,b)
 n=0
 for i,(a,e) in enumerate(z):
  u=gf(a,a)
  for j in nodes:u=gf(u,qv(j,a))
  prod=gf(gf(e,a),u)
  for j,b in enumerate(y):
   if j!=i:prod=gf(prod,b)
  n^=prod
 return n,d
def prefix(raw,tmp,cut):
 with open(raw,'rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
  nr=struct.unpack_from('<I',mm,28)[0];p=104;reg_maxq=reg_maxb=0
  for _ in range(nr):
   tag,n=struct.unpack_from('<QQ',mm,p);assert tag==0
   nl,nv=struct.unpack_from('<II',mm,p+16);vv=struct.unpack_from('<'+'I'*nv,mm,p+24+nl)
   reg_maxq=max(reg_maxq,max((v&0x7fffffff for v in vv if v>>31),default=-1)+1);reg_maxb=max(reg_maxb,max((v for v in vv if not v>>31),default=-1)+1);p+=16+n
  rend=p;sec={}
  while p<len(mm):
   k,n=struct.unpack_from('<QQ',mm,p);sec[k]=(p+16,n);p+=16+n
  op=np.frombuffer(mm,dtype='u1',offset=sec[1][0],count=cut);assert np.count_nonzero(op==129)==np.count_nonzero(op==1)
  a3=int(np.count_nonzero((op&48)==48));a2=int(np.count_nonzero((op&48)==32));a1=int(np.count_nonzero((op&48)==16));bits=int(np.count_nonzero(op&64));conds=int(np.count_nonzero(op&128));angles=int(np.count_nonzero((op&127)==19));ntags=int(np.count_nonzero(op==6))
  o,_=sec[11];nt=struct.unpack_from('<Q',mm,o)[0];end=np.frombuffer(mm,dtype='<u8',offset=o+8,count=ntags).copy();tagend=int(end[-1]);tagstart=o+8+8*nt
  ns=(cut,a3,a3,a3,a2,a2,a1,bits,conds,angles);qmax,bmax=reg_maxq,reg_maxb
  for j in range(2,10):
   if ns[j-1]:
    z=np.frombuffer(mm,dtype='<u4',offset=sec[j][0],count=ns[j-1]);mx=int(z.max())+1;del z
    if j<8:qmax=max(qmax,mx)
    else:bmax=max(bmax,mx)
  hd=bytearray(mm[:104]);struct.pack_into('<2I',hd,20,qmax,bmax);struct.pack_into('<9Q',hd,32,cut,a3,a2,a1,bits,conds,angles,ntags,tagend)
  with open(tmp,'wb')as out:
   out.write(hd);out.write(mm[104:rend])
   for j in range(1,11):
    stride=1 if j==1 else 16 if j==10 else 4;pos=sec[j][0];n=stride*ns[j-1];out.write(struct.pack('<QQ',j,n))
    for k in range(pos,pos+n,4<<20):out.write(mm[k:min(k+(4<<20),pos+n)])
   out.write(struct.pack('<QQQ',11,8+8*ntags+tagend,ntags));out.write(end.tobytes());out.write(mm[tagstart:tagstart+tagend])
  del op
 return km.Circuit.from_file(str(tmp),format='kmb')
# Capture original actual 864-live seam from hash-pinned balanced prefix.
raw=A/'f1cost52.kmb';frozen=np.load(A/'narrow/narrow-delivery/chart/frozen.npz')
fixtures=json.loads((A/'strict-native-fixture-receipt.json').read_text())['rows']
metadata=json.loads((A/'narrow/narrow-delivery/chart/frozen.json').read_text())['meta']
ss=[];bb=[];words=[]
for r in fixtures:
 ix,t=r['source'],r['shift'];ss.append([F.mul(int(s),F.pow(2,(t*j)%4095)) for j,s in enumerate(frozen['syndrome'][ix],1)])
 bb.append(np.roll(frozen['mask'][ix],t));words.append([((2*(j+t))%4095,gf(e,e))for j,e in metadata[ix]['word']])
ss=np.array(ss);bb=np.array(bb);spec=off.ProblemSpecDQI.benchmark_instance()
with tempfile.TemporaryDirectory() as d:pre=prefix(raw,Path(d)/'prefix.kmb',15220793)
q,b,anc=off.validate_registers(pre,spec);q=km.array(q);b=km.array(b)
sim=km.Simulator(batch_size=len(fixtures),seed=202612311555)
sim.use_same_registers_as(pre);sim.write_across_shots(q,off.to_bits(ss,12));sim.write_across_shots(b,off.to_bits(bb,12));sim.do(pre)
source=sim.read_across_shots(km.array([km.q(i) for i in range(864)]))
assert not sim.read_across_shots(km.array([km.q(i) for i in range(864,pre.num_qubits)])).any()
# Fresh legal shift-orbit prefix panel from the complete 889Q donor.
# Select disjoint shift labels before any native result is inspected.
orbit_rng=np.random.default_rng(202612311877);new_ss=[];new_masks=[];new_words=[];orbit_labels=[]
for ix in sorted({r['source'] for r in fixtures if r['admitted']}):
 used={r['shift'] for r in fixtures if r['source']==ix}
 shifts=orbit_rng.choice([t for t in range(4095) if t not in used],16,replace=False)
 for t0 in shifts:
  t=int(t0);orbit_labels.append((ix,t))
  new_ss.append([F.mul(int(v),F.pow(2,(t*j)%4095)) for j,v in enumerate(frozen['syndrome'][ix],1)])
  new_masks.append(orbit_rng.integers(0,4096,4095,dtype=np.int64))
  new_words.append([((2*(j+t))%4095,gf(e,e))for j,e in metadata[ix]['word']])
assert len(set(orbit_labels))==len(orbit_labels)==256
assert len({tuple(v)for v in new_ss})==256 and not {tuple(v)for v in new_ss}&{tuple(int(x)for x in v)for v in ss}
freshsim=km.Simulator(batch_size=len(orbit_labels),seed=202612311878)
freshsim.use_same_registers_as(pre);freshsim.write_across_shots(q,off.to_bits(np.asarray(new_ss),12));freshsim.write_across_shots(b,off.to_bits(np.asarray(new_masks),12));freshsim.do(pre)
fresh_seam=freshsim.read_across_shots(km.array([km.q(i) for i in range(864)]))
assert not freshsim.read_across_shots(km.array([km.q(i) for i in range(864,pre.num_qubits)])).any()

rng=np.random.default_rng(202612311556);rnd=rng.integers(0,2,(864,1024),dtype=np.uint8).astype(bool);rnd[768:792,:512]=False
for j in range(256,512):rnd[(j%32)*24:(j%32+1)*24,j]=False
adverse=rng.integers(0,2,(864,512),dtype=np.uint8).astype(bool)
adverse[768:792,:]=False
forced=0
for lane in range(512):
 # Solve linear fractional forward n32=A*n0+B, d0=1.
 u,v=1,0;a,b=0,1
 for j in range(32):
  p1=word(adverse,j*24+12,lane)
  u,v=v^gf(p1,u),u;a,b=b^gf(p1,a),a
 if lane<256 and u:
  n0=gf(a,powgf(u,4094))
  adverse[816:828,lane]=[(n0>>i)&1 for i in range(12)]
  forced+=1
 if lane>=256:
  # nonzero borrowed P32 for explicit guard-negative lanes.
  adverse[768+(lane%24),lane]=True
assert forced>=250
q864=km.array([km.q(i) for i in range(864)]);qa=km.array([km.q(i) for i in range(887)])
def run(c,s,seed):
 z=km.Simulator(batch_size=s.shape[1],seed=seed,counting_operations=True);z.use_same_registers_as(c)
 z.write_across_shots(q864,s);z.do(c);return z
def read(z):return z.read_across_shots(qa)
# Point choices: 0 checks impossible nonzero roots, 1 fixed; both are
# predetermined. Also select two positive-root points from archived support
# to ensure diagnostics detect phase omission, explicitly not blind.
counts=collections.Counter(j for r,w in zip(fixtures,words) if r['admitted'] for j,e in w)
points=[0,1]+[powgf(2,j) for j,k in counts.most_common(3) if j!=0][:2]
assert len(set(points))==len(points)==4
# Host-only reconstruction-map audit: the two head coefficients can be
# retired if and only if D mod q is nonzero. This does not claim a native
# full polynomial schedule or that retained endpoint words fit.
def pmul(a,b):
 z=[0]*(len(a)+len(b)-1)
 for i,v in enumerate(a):
  for j,w in enumerate(b):z[i+j]^=gf(v,w)
 return z
def padd(a,b):
 z=[0]*max(len(a),len(b))
 for i,v in enumerate(a):z[i]^=v
 for i,v in enumerate(b):z[i]^=v
 return z
def divq(a,q0):
 z=a[:];q=[0]*max(0,len(z)-2)
 for i in reversed(range(2,len(z))):
  v=z[i];q[i-2]=v;z[i]=0;z[i-1]^=v;z[i-2]^=gf(v,q0)
 return q,(z+[0,0])[:2]
def trim(a):
 a=list(a)
 while a and not a[-1]:a.pop()
 return a
def extension_inv(r,c):
 a,b=r;norm=gf(a,a)^gf(a,b)^gf(c,gf(b,b))
 assert norm!=0
 inv=powgf(norm,4094)
 return [gf(a^b,inv),gf(b,inv)]
def poly_audit(m):
 rows=[]
 for lane,r in enumerate(fixtures):
  if not r['admitted']:continue
  n=[H[16],1,1];d=[word(m,k,lane)for k in (768,804,828,780)]
  nonunits=[]
  for i in reversed(range(32)):
   p=[word(m,24*i,lane),word(m,24*i+12,lane)];c=H[nodes[i]]
   nxt=padd(pmul([c,1,1],n),pmul(p,d))
   _,res=divq(d,c);_,nres=divq(nxt,c)
   if any(res):
    _,pr=divq(pmul(nres,extension_inv(res,c)),c);assert pr==p
    back,rem=divq(padd(nxt,pmul(pr,d)),c)
    assert trim(back)==trim(n)and not any(rem)
   else:
    # Construct explicit collision: perturb P by 1, perturb N by D/q.
    quo,rem=divq(d,c);assert not any(rem)
    alt= p[:];alt[0]^=1
    assert padd(pmul([c,1,1],padd(n,quo)),pmul(alt,d))==nxt
    nonunits.append(i)
   n,d=d,nxt
  assert len(d)==36 and d[-1]==r['normalized_terminal_jet_and_determinant']['leading_D35']
  # Independent direct support locator coefficients (no reconstruction).
  L=[1]
  for j,e in words[lane]:L=pmul(L,[powgf(2,j),1])
  assert d==[gf(v,d[-1])for v in L]
  rows.append({'lane':lane,'nonunit_steps':nonunits,'degree':len(d)-1,'leading':d[-1]})
 # Negative controls outside admitted selector: when D=q*R, two
 # independently varying field coefficients in P yield colliding outputs.
 collisions=0
 for c in H:
  q=[c,1,1];R=[7,12,39];D=pmul(q,R);N=[5,14,9,21];P=[21,52]
  Y=padd(pmul(q,N),pmul(P,D))
  for delta in ([1,0],[0,1],[37,112]):
   N2=padd(N,pmul(delta,R));P2=padd(P,delta)
   assert trim(padd(pmul(q,N2),pmul(P2,D)))==trim(Y)
   assert (N2,P2)!=(N,P)
   collisions+=1
 result={'explicit_singular_collision_controls':collisions,'scope':'host conditional reversible polynomial map; not a native schedule','selected_actual_lanes':len(rows),'steps':sum(32 for r in rows),'nonunit_steps':sum(len(r['nonunit_steps'])for r in rows),'nonunit_lanes':sum(bool(r['nonunit_steps'])for r in rows),'rows':rows,'conditional_injective_iff':'D mod q != 0; if zero, 2 GF4096-coefficient kernel and 24 bits of retained information required in this local map','final_polynomial_words':71,'final_polynomial_bits':852,'endpoint_and_carry_preserved_words':4,'naive_live_bits':900}
 (OUT/'terminal-poly-audit.json').write_text(json.dumps(result,indent=2)+'\n')
 print('poly-audit',result,flush=True)
poly_audit(read(run(mid,source,202612311701)))
mid_r4=circuit(forward)
base_mid_cost=int(mid.operation_statistics().num_toffoli_like);new_mid_cost=int(mid_r4.operation_statistics().num_toffoli_like)
r2_round_r4=circuit(forward+probe+reverse)
r2_base_cost=int(roundtrip.operation_statistics().num_toffoli_like);r2_new_cost=int(r2_round_r4.operation_statistics().num_toffoli_like)
print('R2 replacement costs',base_mid_cost,new_mid_cost,r2_base_cost,r2_new_cost,flush=True)
rows=[];cost=[]
for x in points:
 ev,n,d=evaluation(x);zmark=phase_point(d)
 local=circuit(ev+zmark+ev[::-1])
 comp=circuit(forward+ev+zmark+ev[::-1]+reverse)
 mid_query=circuit(forward+ev)
 neg=circuit(forward+ev+phase_point(d,negative=True)+ev[::-1]+reverse)
 bad_hmr=circuit(forward+ev+phase_point(d,fail_payment=True)+ev[::-1]+reverse)
 old=km.Circuit.from_file(str(A/f'r3/private-r3-fixed/study-artifacts/quantum_r3/point-{x}-roundtrip.kmb'),format='kmb')
 assert old.num_qubits==887
 assert all(c.num_qubits==887 for c in (comp,mid_query,neg))
 fn=OUT/f'r4-redundant-point-{x}-roundtrip.kmb';comp.to_file(str(fn),format='kmb')
 cost.append({'point':x,'width':comp.num_qubits,'incremental_T':int(local.operation_statistics().num_toffoli_like),'incremental_instructions':len(local),'roundtrip_T':int(comp.operation_statistics().num_toffoli_like),'baseline_roundtrip_T':int(old.operation_statistics().num_toffoli_like),'T_removed':int(old.operation_statistics().num_toffoli_like)-int(comp.operation_statistics().num_toffoli_like),'roundtrip_instructions':len(comp),'sha256':sha(fn)})
 for name,s in [('actual54',source),('dirty1024',rnd),('adversarial512',adverse),('fresh_orbit256',fresh_seam)]:
  for seed in [202612311701,202612311702]:
   zold=run(mid,s,seed);m=read(zold)
   znew=run(mid_r4,s,seed);mm=read(znew)
   assert not mm[882].any()
   assert np.array_equal(mm[:882],m[:882]) and np.array_equal(mm[883:],m[883:])
   # Check explicit native normalized v0*d_B unit relation against the exact
   # independent scalar inverse recurrence. Never substitute support truth.
   inv_checks=0;zero_nB=0
   for lane in range(s.shape[1]):
    if not m[864,lane]:continue
    nb=word(m,816,lane)
    if not nb:zero_nB+=1;assert not m[883,lane];continue
    n0,d0=1,word(m,780,lane)
    for j in reversed(range(32)):n0,d0=d0,n0^gf(word(m,j*24+12,lane),d0)
    assert gf(d0,nb)==1 and m[882,lane]
    inv_checks+=1
   if name=='adversarial512':assert zero_nB>=250
   assert np.array_equal(znew.read_phase_flipped_across_shots(),zold.read_phase_flipped_across_shots())
   z=run(mid_query,s,seed);a=read(z)
   assert not z.read_phase_flipped_across_shots().any()
   ex=np.array([eval_host(m,x,i) for i in range(s.shape[1])])
   got=np.array([(word(a,865,i),word(a,768,i))for i in range(s.shape[1])])
   assert np.array_equal(ex,got), (x,name,'recurrence')
   assert np.array_equal(a[:768],m[:768])
   actual_count=0;actual_positives=0
   if name=='actual54':
    for i,r in enumerate(fixtures):
     assert bool(m[883,i])==r['admitted']
     if r['admitted']:
      expected=support_host(words[i],x);lead=r['normalized_terminal_jet_and_determinant']['leading_D35']
      expected=tuple(gf(v,lead) for v in expected)
      assert tuple(got[i])==expected,(x,i,tuple(got[i]),expected)
      actual_count+=1;actual_positives+=int(expected[1]==0)
   if name=='fresh_orbit256':
    for i,w in enumerate(new_words):
     if m[883,i]:
      expected=support_host(w,x);leading=powgf(word(m,816,i),4094)
      expected=tuple(gf(v,leading)for v in expected)
      assert tuple(got[i])==expected,(x,i,tuple(got[i]),expected)
      actual_count+=1;actual_positives+=int(expected[1]==0)
    assert actual_count>=250,(actual_count,'fresh strict selector coverage')
   expected_phase=m[883]&(ex[:,1]==0)
   z=run(comp,s,seed);a=read(z);ve=int((a[:864]^s).any(axis=0).sum());ae=int(a[864:].any(axis=0).sum());pe=int((z.read_phase_flipped_across_shots()^expected_phase).sum());assert not(ve or ae or pe)
   zo=run(old,s,seed);assert np.array_equal(read(zo),a)and np.array_equal(zo.read_phase_flipped_across_shots(),z.read_phase_flipped_across_shots())
   z=run(neg,s,seed);omitted=int((z.read_phase_flipped_across_shots()^expected_phase).sum());assert omitted==int(expected_phase.sum())
   bad=run(bad_hmr,s,seed);hmr_omitted=int((bad.read_phase_flipped_across_shots()^expected_phase).sum());assert np.array_equal(read(bad),a)
   r=dict(point=x,panel=name,seed=seed,lanes=s.shape[1],independent_support_checks=actual_count,actual_positive_roots=actual_positives,selected=int(m[883].sum()),phase_positives=int(expected_phase.sum()),inverse_invariant_checks=inv_checks,zero_nB_guard_refusals=zero_nB,omitted_phase_detected=omitted,omitted_hmr_payment_detected=hmr_omitted,value_errors=ve,ancilla_errors=ae,phase_errors=pe)
   rows.append(r);print(r,flush=True)
# 4095-point direct path repeats query only after one selector construction.
# This is pricing an unrolled diagnostic scan, not a phase-correct decoder.
perpoint=cost[-1]['incremental_T']
assert all(r['incremental_T']==perpoint and r['T_removed']>0 for r in cost)
assert sum(r['omitted_hmr_payment_detected']for r in rows)>0
result=dict(passed=True,scope='R4 HMR-pebbling plus exact endpoint-B leading guard redundancy; complete selected point semantics matched on archived and fresh adversarial lanes. No amplitude recovery or full decoder score.',complete_decoder=False,admitted=False,width=887,pins=pins,points=points,point_selection='0/1 predetermined; two positive points from archived supports, not blind generalization',cost=cost,rows=rows,total_lanes=sum(r['lanes']for r in rows),actual_support_checks=sum(r['independent_support_checks']for r in rows),actual_positive_root_checks=sum(r['actual_positive_roots']for r in rows),omissions_detected=sum(r['omitted_phase_detected']for r in rows),direct_scan_diagnostic_T=r2_new_cost+4095*perpoint,r2_base_cost=r2_base_cost,r2_new_cost=r2_new_cost,r2_mid_base=base_mid_cost,r2_mid_new=new_mid_cost,splices=splices,hmr_omissions_detected=sum(r['omitted_hmr_payment_detected']for r in rows),inverse_invariant_checks=sum(r['inverse_invariant_checks']for r in rows),zero_nB_guard_refusals=sum(r['zero_nB_guard_refusals']for r in rows),forced_nB_zero=forced,endpoint_anf_steps=32,endpoint_anf_bit_checks=1536,fresh_legal_orbit_labels=orbit_labels,fresh_legal_actual_checks=sum(r['independent_support_checks']for r in rows if r['panel']=='fresh_orbit256'))
(OUT/'terminal-redundant-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
