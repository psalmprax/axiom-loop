"""AXIOM-NEXUS R6: virtual-affine inverse and zero-safe shared polynomial bank.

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
parser.add_argument('--width',type=int,choices=[887,889],default=887)
parser.add_argument('--compose',action='store_true')
parser.add_argument('--gray-inverse',action='store_true')
parser.add_argument('--global-chart',action='store_true',help='allow reversible unconditional packing on rejected branch; requires masked phase')
parser.add_argument('--emit-chain',action='store_true',help='serialize and replay exact physical 32-head parts (requires --compose)')
args=parser.parse_args()
assert args.global_chart, 'pivot requires global chart'
WIDTH=args.width
A=args.assets.resolve();OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={
 'r4/private-r4/study-artifacts/quantum_r4/r4-redundant-point-4-roundtrip.kmb':'58f0badd83f6c7bc4b69627b3f36689d555573c13f1f7feba0137e947ca37188',
 'r4/private-r4/study-artifacts/quantum_r4/r4-redundant-point-3238-roundtrip.kmb':'3382c567f8e74932877566d70eb7e79472e35a705497a88cf5286cf3c5083476',
 'r4/private-r4/study-artifacts/quantum_r4/r4-redundant-point-1-roundtrip.kmb':'4cc825bf3f23b2f909ec0190da0582610764947129cdfed9d6fe5ab184e955a1',
 'r4/private-r4/study-artifacts/quantum_r4/r4-redundant-point-0-roundtrip.kmb':'9ed33b0b9063803735fd8a9bad20a92df2a23ef79f65a5206ecd699225961739',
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
proc=subprocess.run([sys.executable,str(Path(__file__).with_name('prove_endpoint_a.py')),str(A),str(OUT/'endpoint-a-anf-receipt.json')],capture_output=True,check=True)
(OUT/'endpoint-a-anf.log').write_bytes(proc.stdout+proc.stderr)
assert json.loads((OUT/'endpoint-a-anf-receipt.json').read_text())['bit_checks']==1536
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
# R4 starts with physical 887Q. The actual donor prefix also proves
# q887,q888 clean. 889Q deliberately uses both extra helper wires, rather
# than padding, to remove dirty cancellation and HMR-clean the products.
if WIDTH==889:
 header=[f'APPEND_TO_REGISTER q{i} r0' for i in range(889)]+['REGISTER r0']
 qa=km.array([km.q(i) for i in range(889)])
# 9-clean-helper controlled inverse-XOR in GF(2^12), independently
# synthesized using two quadratic tower norms and dirty parity accumulation.
def row_columns(cols):
 return [sum(((c>>j)&1)<<i for i,c in enumerate(cols))for j in range(len(cols))]
def apply_cols(cols,x):
 z=0
 for i,v in enumerate(cols):
  if x>>i&1:z^=v
 return z
def tower_basis(degree):
 f=km.GF2Field(degree);half=degree//2;bfield=km.GF2Field(half)
 def test(x):
  y=0
  for i in range(half+1):
   if bfield.modulus>>i&1:y^=f.pow(x,i)
  return y
 beta=next(x for x in range(2,1<<degree)if test(x)==0)
 theta=next(x for x in range(2,1<<degree)if f.pow(x,1<<half)^x==1)
 sub=[f.pow(beta,i)for i in range(half)]
 fr=sub+[f.mul(theta,v)for v in sub]
 table={apply_cols(fr,x):x for x in range(1<<degree)}
 assert len(table)==1<<degree
 to=[table[1<<i]for i in range(degree)]
 delta=table[f.mul(theta,theta)^theta]
 assert delta<1<<half
 trace=0;u=delta
 for _ in range(half):trace^=u;u=bfield.mul(u,u)
 assert trace==1
 return fr,to,delta
F6=km.GF2Field(6);F3=km.GF2Field(3)
fr12,to12,delta12=tower_basis(12);fr6,to6,delta6=tower_basis(6)
def sym_tensor(degree,f):
 terms=[]
 for i in range(degree):
  w=f.pow(2,2*i)
  for j in range(degree):
   if j!=i:w^=f.pow(2,i+j)
  if w:terms.append((1<<i,1<<i,w))
 for i in range(degree):
  for j in range(i+1,degree):
   m=(1<<i)|(1<<j);terms.append((m,m,f.pow(2,i+j)))
 for i in range(degree):
  for j in range(degree):
   z=0
   for a,b,w in terms:
    if a>>i&b>>j&1:z^=w
   assert z==f.mul(1<<i,1<<j)
 return terms
from frobenius_rank15 import rank15
T6=rank15(F6,km.GF2Field(2));T3=sym_tensor(3,F3)
def add_columns(src,dst,cols):
 return [f'CX q{a} q{b}' for i,a in enumerate(src)for j,b in enumerate(dst)if cols[i]>>j&1]
def prod_small(a,b,t,terms):
 assert not(set(a)&set(b)or set(a)&set(t)or set(b)&set(t))
 g=[]
 for ma,mb,mt in terms:
  pa,ga=parity_frame(a,ma);pb,gb=parity_frame(b,mb)
  ids=[q for i,q in enumerate(t)if mt>>i&1];pt=ids[0];gt=[f'CX q{pt} q{q}'for q in ids[1:]]
  g+=ga+gb+gt+[f'CCX q{pa} q{pb} q{pt}']+gt[::-1]+gb[::-1]+ga[::-1]
 return g
def norm(a,b,t,field,delta,terms):
 return prod_small(a,b,t,terms)+add_columns(a,t,[field.mul(1<<i,1<<i)for i in range(len(a))])+add_columns(b,t,[field.mul(delta,field.mul(1<<i,1<<i))for i in range(len(b))])
def invert3(w):
 g=[]
 for i in range(1,8):
  j=F3.invert(i)
  if i>=j:continue
  path=[i];v=i
  for k in range(3):
   if (i^j)>>k&1:v^=1<<k;path.append(v)
  pairs=list(zip(path,path[1:]));pairs+=pairs[-2::-1]
  for a,b in pairs:
   target=(a^b).bit_length()-1;other=[k for k in range(3)if k!=target]
   flips=[f'X q{w[k]}'for k in other if not(a>>k&1)]
   g+=flips+[f'CCX q{w[other[0]]} q{w[other[1]]} q{w[target]}']+flips
 return g
# β of inv(norm6) is bilinear in six-bit tower norm and three-bit invnorm.
# Each output form splits into ≤3 rank-one products by column, no ancilla.
def invnorm_masks(mask):
 rows=[]
 for j in range(3):
  v=0
  for i in range(6):
   a=(1<<i)&7;b=(1<<i)>>3
   z=F3.mul(a^b,1<<j)|(F3.mul(b,1<<j)<<3)
   if (apply_cols(fr6,z)&mask).bit_count()&1:v|=1<<i
  if v:rows.append((v,j))
 return rows
# Need one borrowed arbitrary dirty bit r and separate dirty MCX helper h.
def controlled_inverse(c,t,sel,helpers,dirty):
 assert len(c)==len(t)==12 and len(helpers)==9 and len(dirty)==2
 assert len(set(c+t+helpers+dirty+[sel]))==36
 u=helpers[:6];w=helpers[6:];r,h=dirty
 clean=(WIDTH==889)
 if clean:r,h=887,888
 cleanbit=roundtrip.num_bits+64
 a,b=c[:6],c[6:];ta,tb=t[:6],t[6:]
 map_c=linear(c,to12);map_t=linear(t,to12)
 norm6=norm(a,b,u,F6,delta12,T6);map_u=linear(u,to6)
 norm3=norm(u[:3],u[3:],w,F3,delta6,T3);inv3=invert3(w)
 # Form output (a+b)*inv(norm), b*inv(norm) in tower coordinates.
 def accumulate(left,target):
  gates=[]
  for ma,mb,mt in T6:
   pa,ga=parity_frame(left,ma)
   beta=[];cleanup=[]
   for mask,j in invnorm_masks(mb):
    pu,gu=parity_frame(u,mask)
    beta+=gu+[f'CCX q{pu} q{w[j]} q{r}']+gu[::-1]
    cleanup+=gu+[f'CZ q{pu} q{w[j]} if b{cleanbit}']+gu[::-1]
   ids=[q for i,q in enumerate(target)if mt>>i&1];pt=ids[0];gt=[f'CX q{pt} q{q}'for q in ids[1:]]
   if clean:
    # r=bilinear form, h=selector*alpha. HMR both with exact CZ
    # debt repayment; extra physical wires eliminate the dirty sandwich.
    gates+=ga+gt+beta+[f'CCX q{sel} q{pa} q{h}',f'CCX q{h} q{r} q{pt}',f'HMR q{h} b{cleanbit}',f'CZ q{sel} q{pa} if b{cleanbit}',f'HMR q{r} b{cleanbit}']+cleanup+gt[::-1]+ga[::-1]
   else:
    cx3=dirty_mcx([sel,pa,r],pt,[h])
    gates+=ga+gt+beta+cx3+beta[::-1]+cx3+gt[::-1]+ga[::-1]
  return gates
 conjugate=[f'CX q{qb} q{qa}'for qa,qb in zip(a,b)]
 return map_c+map_t+norm6+map_u+norm3+inv3+conjugate+accumulate(a,ta)+conjugate+accumulate(b,tb)+inv3[::-1]+norm3[::-1]+map_u[::-1]+norm6[::-1]+map_t[::-1]+map_c[::-1]
# Independent algebra check for every scalar, both field layers, including zero.
for v in range(4096):
 z=apply_cols(to12,v);a=z&63;b=z>>6
 u=F6.mul(a,a)^F6.mul(a,b)^F6.mul(delta12,F6.mul(b,b))
 zz=apply_cols(to6,u);e=zz&7;f=zz>>3
 w=F3.mul(e,e)^F3.mul(e,f)^F3.mul(delta6,F3.mul(f,f))
 w=F3.invert(w)if w else 0
 ui=apply_cols(fr6,F3.mul(e^f,w)|(F3.mul(f,w)<<3))
 got=apply_cols(fr12,F6.mul(a^b,ui)|(F6.mul(b,ui)<<6))
 assert got==(powgf(v,4094)if v else 0)
scratch9=[877,878,879,880,881,882,884,885,886]
# Affine scalar view c=A*r+b (possibly rank deficient). Its virtual forms
# are evaluated reversibly without materializing another 12-bit word.
def affine_forms(cols,const,outer):
 cols=[apply_cols(outer,v)for v in cols];val=apply_cols(outer,const)
 return [(sum(((c>>j)&1)<<i for i,c in enumerate(cols)),(val>>j)&1)for j in range(len(outer))]
def combine(forms,mask):
 a=b=0
 for i,(m,c) in enumerate(forms):
  if mask>>i&1:a^=m;b^=c
 return a,b
def expose(w,form):
 m,c=form
 if not m:return None,[],c
 q,g=parity_frame(w,m)
 if c:g=g+[f'X q{q}']
 return q,g,0
def same_product(w,A,B,target,mt):
 ids=[q for i,q in enumerate(target)if mt>>i&1]
 if not ids:return []
 t=ids[0];fan=[f'CX q{t} q{q}'for q in ids[1:]]
 a,ca=A;b,cb=B
 if not a:
  if not ca:return []
  q,g,c=expose(w,B);root=f'CX q{q} q{t}'if q is not None else f'X q{t}'if c else None
  return fan+g+([root]if root else [])+g[::-1]+fan[::-1]
 if not b:return same_product(w,B,A,target,mt)
 if a==b:
  return []if ca!=cb else same_product(w,(0,1),A,target,mt)
 pa,ga=parity_frame(w,a);i=w.index(pa);bb=b^((a^(1<<i))if b>>i&1 else 0)
 k=next(j for j in range(len(w))if j!=i and bb>>j&1);pb=w[k]
 gb=[f'CX q{q} q{pb}'for j,q in enumerate(w)if j!=k and bb>>j&1]
 flips=([f'X q{pa}']if ca else [])+([f'X q{pb}']if cb else [])
 return fan+ga+gb+flips+[f'CCX q{pa} q{pb} q{t}']+flips[::-1]+gb[::-1]+ga[::-1]+fan[::-1]
def affine_xor_linear(w,forms,target,cols):
 g=[]
 for f,col in zip(forms,cols):
  if col:g+=same_product(w,(0,1),f,target,col)
 return g
def affine_norm(w,A,B,t,field,delta,terms):
 g=[]
 for ma,mb,mt in terms:g+=same_product(w,combine(A,ma),combine(B,mb),t,mt)
 g+=affine_xor_linear(w,A,t,[field.mul(1<<i,1<<i)for i in range(len(A))])
 g+=affine_xor_linear(w,B,t,[field.mul(delta,field.mul(1<<i,1<<i))for i in range(len(B))])
 return g
CBIT=roundtrip.num_bits+96
def affine_inverse(w,cols,const,target,ctrl,helpers,dirty,clean_extra=None):
 assert len(w)==len(target)==12 and len(helpers)==9
 u=helpers[:6];v=helpers[6:];r,h=dirty
 if clean_extra is not None:r=clean_extra
 forms=affine_forms(cols,const,to12);A=forms[:6];B=forms[6:];C=[(a^b,c^d)for (a,c),(b,d)in zip(A,B)]
 norm6=affine_norm(w,A,B,u,F6,delta12,T6);map_u=linear(u,to6)
 norm3=norm(u[:3],u[3:],v,F3,delta6,T3);inv3=invert3(v);map_t=linear(target,to12)
 def acc_pair():
  g=[]
  for ma,mb,mt in T6:
   roots=[]
   for forms,dst in ((C,target[:6]),(B,target[6:])):
    pa,ga,c=expose(w,combine(forms,ma))
    if pa is None and not c:continue
    ids=[q for i,q in enumerate(dst)if mt>>i&1];pt=ids[0];fan=[f'CX q{pt} q{q}'for q in ids[1:]]
    if ctrl is None:cx=[f'CX q{r} q{pt}']if pa is None else [f'CCX q{pa} q{r} q{pt}']
    else:cx=[f'CCX q{ctrl} q{r} q{pt}']if pa is None else dirty_mcx([ctrl,pa,r],pt,[h])
    roots+=ga+fan+cx+fan[::-1]+ga[::-1]
   if not roots:continue
   beta=[];clean=[]
   for mask,j in invnorm_masks(mb):
    pu,gu=parity_frame(u,mask);beta+=gu+[f'CCX q{pu} q{v[j]} q{r}']+gu[::-1]
    clean+=gu+[f'CZ q{pu} q{v[j]} if b{CBIT}']+gu[::-1]
   if clean_extra is None:g+=beta+roots+beta[::-1]+roots
   else:g+=beta+roots+[f'HMR q{r} b{CBIT}']+clean
  return g
 return map_t+norm6+map_u+norm3+inv3+acc_pair()+inv3[::-1]+norm3[::-1]+map_u[::-1]+norm6[::-1]+map_t[::-1]
from shear_groups import cover_forms
def affine_shear(r,cols,const,x,y,ctrl,aux):
 forms=affine_forms(cols,const,[1<<i for i in range(12)]);g=[]
 if ctrl is None:
  assert len(set(r+x+y))==36
  for ma,mb,mt in terms:
   pa,ga,c=expose(r,combine(forms,ma))
   if pa is None and not c:continue
   pb,gb=parity_frame(x,mb)
   ids=[q for i,q in enumerate(y)if mt>>i&1];pt=ids[0];fan=[f'CX q{pt} q{q}'for q in ids[1:]]
   root=f'CX q{pb} q{pt}' if pa is None else f'CCX q{pa} q{pb} q{pt}'
   g+=ga+gb+fan+[root]+fan[::-1]+gb[::-1]+ga[::-1]
  return g
 assert len(aux) in (8,9) and len(set(aux+r+x+y+[ctrl]))==len(aux)+37
 encoded=[(m|(c<<12),mb,mt) for ma,mb,mt in terms for m,c in [combine(forms,ma)] if m or c]
 groups=cover_forms([m for m,_,_ in encoded],len(aux))
 for basis,assigned in groups:
  cleanup=[]
  for j,m in enumerate(basis):
   pa,ga,c=expose(r,(m&4095,m>>12))
   if pa is None:
    assert c
    g+=[f'CX q{ctrl} q{aux[j]}'];cleanup.append([f'CX q{ctrl} q{aux[j]}'])
   else:
    g+=ga+[f'CCX q{ctrl} q{pa} q{aux[j]}']+ga[::-1]
    cleanup.append(ga+[f'HMR q{aux[j]} b{CBIT}',f'CZ q{ctrl} q{pa} if b{CBIT}']+ga[::-1])
  for m,mb,mt in encoded:
   if m not in assigned:continue
   pa,ga=parity_frame(aux,assigned[m]);pb,gb=parity_frame(x,mb)
   ids=[q for i,q in enumerate(y)if mt>>i&1];pt=ids[0];fan=[f'CX q{pt} q{q}'for q in ids[1:]]
   g+=ga+gb+fan+[f'CCX q{pa} q{pb} q{pt}']+fan[::-1]+gb[::-1]+ga[::-1]
  for block in cleanup[::-1]:g+=block
 return g
def affine_shear_batch(r,cols,const,pairs,ctrl,aux):
 forms=affine_forms(cols,const,[1<<i for i in range(12)]);g=[]
 assert len(aux) in (8,9)
 # All read-only multiplier words are disjoint from all written destinations,
 # source scalar and cached controlled coordinates remain immutable.
 reads={q for x,y in pairs for q in x};writes={q for x,y in pairs for q in y}
 assert not reads&writes
 assert all(len(set(aux+r+x+y+[ctrl]))==len(aux)+37 for x,y in pairs)
 assert not set(r+aux+[ctrl])&writes
 encoded=[(m|(c<<12),mb,mt) for ma,mb,mt in terms for m,c in [combine(forms,ma)] if m or c]
 groups=cover_forms([m for m,_,_ in encoded],len(aux))
 for basis,assigned in groups:
  cleanup=[]
  for j,m in enumerate(basis):
   pa,ga,c=expose(r,(m&4095,m>>12))
   if pa is None:
    assert c
    g+=[f'CX q{ctrl} q{aux[j]}'];cleanup.append([f'CX q{ctrl} q{aux[j]}'])
   else:
    g+=ga+[f'CCX q{ctrl} q{pa} q{aux[j]}']+ga[::-1]
    cleanup.append(ga+[f'HMR q{aux[j]} b{CBIT}',f'CZ q{ctrl} q{pa} if b{CBIT}']+ga[::-1])
  for m,mb,mt in encoded:
   if m not in assigned:continue
   pa,ga=parity_frame(aux,assigned[m])
   # Expose the controlled scalar parity once over the entire coefficient batch.
   g+=ga
   for x,y in pairs:
    pb,gb=parity_frame(x,mb)
    ids=[q for i,q in enumerate(y)if mt>>i&1];pt=ids[0];fan=[f'CX q{pt} q{q}'for q in ids[1:]]
    g+=gb+fan+[f'CCX q{pa} q{pb} q{pt}']+fan[::-1]+gb[::-1]
   g+=ga[::-1]
  for block in cleanup[::-1]:g+=block
 return g
def inv_shear(r,cols,const,x,y,ctrl,helpers,tmp,dirty,clean_extra=None):
 v=affine_inverse(r,cols,const,tmp,ctrl,helpers,dirty,clean_extra)
 sh=affine_shear(tmp,[1<<i for i in range(12)],0,x,y,ctrl,helpers)
 return v+sh+v+sh
ID=[1<<i for i in range(12)]
# Frobenius is a cyclic permutation in a normal basis. Factor the
# 12-cycle into two disjoint-swap involutions. A dirty branch sandwich
# now wraps each entire involution, not dozens of individual CNOTs.
for theta in range(2,4096):
 normal=[powgf(theta,1<<i)for i in range(12)]
 table={apply_cols(normal,v):v for v in range(4096)}
 if len(table)==4096:break
else:raise AssertionError('normal basis missing')
normal_to=[table[1<<i]for i in range(12)];normal_fr=normal
for i in range(12):assert gf(normal[i],normal[i])==normal[(i+1)%12]
def frob_ops(word,power_):
 p0=[(-i)%12 for i in range(12)];p1=[(1-i)%12 for i in range(12)]
 def invol(p):return ('FROB',word,[(word[i],word[j])for i,j in enumerate(p)if i<j])
 return [invol(p0),invol(p1)]if power_==2 else [invol(p1),invol(p0)]
def s_block(r,cols,const,x,y,ctrl,helpers,tmp,dirty,clean_extra=None):
 sh=affine_shear(r,cols,const,y,x,ctrl,helpers)
 return sh+inv_shear(r,cols,const,x,y,ctrl,helpers,tmp,dirty,clean_extra)+sh
# To apply a nonzero scalar a in place, S_a, F_y^-1, S_a, F_x yields
# x'=a*x,y'=y. All S_a are involutions, Frobenius decomposed into CNOTs.
# If a=0, use zero-safe balanced D_a=S_a S_(a^2) and commutator path.
def scalar_ops(r,cols,const,x,balance,inv=False,zero_safe=False):
 sq=[gf(v,v)for v in cols];sqc=gf(const,const)
 def S(c,k):return ('S',r,c,k,x,balance)
 def L(word,power_):
  return frob_ops(word,power_)
 if not zero_safe:
  ops=[S(cols,const)]+L(balance,2048)+[S(cols,const)]+L(x,2)
 else:
  fourth=[gf(v,v)for v in sq];fourthc=gf(sqc,sqc)
  # D_(a^2), F_y^-1, D_a^-1, F_y, all identity when a=0.
  ops=[S(sq,sqc),S(fourth,fourthc)]+L(balance,2048)+[S(sq,sqc),S(cols,const)]+L(balance,2)
 return ops[::-1]if inv else ops
def emit_op(op,ctrl,helpers,tmp,dirty,clean_extra):
 if op[0]=='S':return s_block(*op[1:],ctrl,helpers,tmp,dirty,clean_extra)
 if op[0] in ('FROB','SWAPS'):
  if op[0]=='FROB':word,pairs=op[1:];pre=linear(word,normal_to);post=linear(word,normal_fr)
  else:pairs=op[1];pre=[];post=[]
  gates=[]
  for a,b in pairs:gates.extend([f'CX q{a} q{b}',f'CX q{b} q{a}' if ctrl is None else f'CCX q{ctrl} q{b} q{a}',f'CX q{a} q{b}'])
  return pre+gates+post
 g=op[1];assert g.startswith('CX ');a,b=g.split()[1:];return [g]if ctrl is None else [f'CCX q{ctrl} {a} {b}']
# Native exact local proof bank uses 71 12-bit words, two dirty carry
# words, two selector/history bits. 9 clean helpers (887), or 11 (889).
def word_at(i):return list(range(12*i,12*(i+1)))
BANK_SEL=876;BRANCH_DIRTY=877;BAL=word_at(71);TMP=word_at(72)
HELP=list(range(878,887));E=888 if WIDTH==889 else None
HEADER=[f'APPEND_TO_REGISTER q{i} r0'for i in range(WIDTH)]+['REGISTER r0']
def bc(g):return km.Circuit('\n'.join(HEADER+g))
def mark_nonzero(r,sel,target,helpers,zero=False,other=None):
 # Mark selector && (nonzero(r) or zero(r)); optional r0!=0 when r1==0.
 flips=[f'X q{x}'for x in r]
 g=flips+hmr_chain([sel]+r,helpers,lambda a,b:f'CCX q{a} q{b} q{target}')+flips
 if not zero:return [f'CX q{sel} q{target}']+g
 if other is None:return g
 # subtract sel && zero(r1) && zero(r0): 25 controls, borrow carry.
 flips2=[f'X q{x}'for x in r+other]
 dirty=BAL+TMP[:11]
 return g+flips2+dirty_mcx([sel]+r+other,target,dirty)+flips2[::-1]
def prior_quadratic_update(p0,p1,r0,r1,delta,dirty,inverse=False):
 # On nonzero r1, t=r0/r1, u'=u+(t+1)v; then high=r1*u',
 # low=r1*(t²+t+c)*v+t*high. Swap. Restore r0. On r1=0,r0 nonzero,
 # both scale by r0. At zero R or selector false, identity.
 sets=[]
 def build(ctrl,zero):
  ops=[]
  def add_scalar(r,x,cols=ID,const=0,inv=False):ops.extend(scalar_ops(r,cols,const,x,BAL,inv=inv,zero_safe=False))
  if zero:
   add_scalar(r0,p0);add_scalar(r0,p1)
  else:
   add_scalar(r1,r0,inv=True)
   ops.append(('SH',r0,ID,1,p1,p0))
   add_scalar(r1,p0);add_scalar(r1,p1)
   affine=[gf(1<<i,1<<i)^(1<<i)for i in range(12)]
   add_scalar(r0,p1,affine,delta)
   ops.append(('SH',r0,ID,0,p0,p1))
   ops.append(('SWAPS',list(zip(p0,p1))))
   add_scalar(r1,r0)
  return ops
 def emit(op,ctrl):
  if op[0]=='SH':return affine_shear(*op[1:],ctrl,HELP)
  return emit_op(op,ctrl,HELP,TMP,dirty,E)
 out=[]
 for zero in (False,True):
  ctrl=887 if WIDTH==889 else BRANCH_DIRTY
  mark=mark_nonzero(r1,BANK_SEL,ctrl,HELP,zero,other=r0 if zero else None)
  ops=build(ctrl,zero)
  if inverse:ops=ops[::-1]
  if WIDTH==889:
   out+=mark
   k=0
   while k<len(ops):
    # Direct Frobenius intertwiner transport: for the same scalar chart,
    # inverse-XOR V commutes with the outer forward shears A and both
    # Frobenius involutions L. B = sh V sh V = V sh V sh.
    # S L S = A sh V sh A L A sh V sh A (two V instead of four).
    if k+3<len(ops) and ops[k][0]=='S' and ops[k+1][0]==ops[k+2][0]=='FROB' and ops[k+3]==ops[k]:
     _,r,cols,const,x,y=ops[k]
     a=affine_shear(r,cols,const,y,x,ctrl,HELP)
     v=affine_inverse(r,cols,const,TMP,ctrl,HELP,dirty,E)
     sh=affine_shear(TMP,ID,0,x,y,ctrl,HELP)
     out+=a+sh+v+sh+a+emit(ops[k+1],ctrl)+emit(ops[k+2],ctrl)+a+sh+v+sh+a
     k+=4
    else:
     out+=emit(ops[k],ctrl);k+=1
   out+=mark
  else:
   for op in ops:
    # Each S, shear, and CNOT is involutive, so dirty control sandwich
    # applies it once iff desired branch, independent of dirty bit value.
    block=emit(op,ctrl);out+=mark+block+mark+block
 return out
if args.gray_inverse:
 from inverse_core import install as install_gray
 install_gray(globals())
def quadratic_update(p0,p1,r0,r1,delta,dirty,inverse=False,borrow=None):
 # On selected lanes BANK_SEL=1, so X initializes it to 0; on all
 # rejected lanes it is the complementary flag. No extra clean bit.
 # Temporarily multiply R by z iff r1=0, preserving branch in BANK_SEL.
 # For any valid selected R!=0, R' has nonzero high coefficient.
 # Undo chart and phase debt before restoring BANK_SEL.
 ctrl=BANK_SEL
 flips=[f'X q{x}'for x in r1]
 mark=flips+hmr_chain(r1,HELP,lambda a,b:f'CCX q{a} q{b} q{ctrl}')+flips
 from rank_transvections import controlled_map
 assert borrow is not None and len(borrow)==12 and len(set(p0+p1+r0+r1+BAL+TMP+borrow+dirty+HELP+[ctrl]))==len(p0+p1+r0+r1+BAL+TMP+borrow+dirty+HELP+[ctrl])
 # On valid selected branch r1=0, swap is exactly R -> zR.
 # On rejected branch it is merely an arbitrary reversible chart.
 rz=[]
 for x,y in zip(r0,r1):rz+=[f'CX q{x} q{y}',f'CCX q{ctrl} q{y} q{x}',f'CX q{x} q{y}']
 zcols=[1<<(i+12)for i in range(12)]+[gf(delta,1<<i)|(1<<(i+12))for i in range(12)]
 pz=controlled_map(p0+p1,zcols,ctrl)
 assert sum(l.startswith('CCX ')for l in pz)==24
 # Carry chart: balance words may evolve by inverse scalar factors.
 # They are not logical outputs of the reconstruction; they must only be
 # restored by inverse replay. Each scalar uses one S_a, not S_a,F,S_a,F.
 # For zero a, S_a is identity; suppress the initial/final swap exactly.
 ops=[]
 def scalar(r,x,cols=ID,const=0,inv=False):ops.append(('SC',r,x,cols,const,inv))
 scalar(r1,r0,inv=True)
 ops.append(('SH',r0,ID,1,p1,p0))
 ops.append(('PAIR',r1,p0,p1))
 affine=[gf(1<<i,1<<i)^(1<<i)for i in range(12)]
 scalar(r0,p1,affine,delta)
 ops.append(('SH',r0,ID,0,p0,p1))
 ops.append(('SWAPS',list(zip(p0,p1))))
 scalar(r1,r0)
 if inverse:ops=ops[::-1]
 def swap_words(x,y):
  return [g for a,b in zip(x,y)for g in (f'CX q{a} q{b}',f'CX q{b} q{a}',f'CX q{a} q{b}')]
 def unit_swap(r,pairs,always=False):
  if always:return [g for x,y in pairs for g in swap_words(x,y)]
  # Test r != 0, with clean extra E where present, or dirty branch bit.
  f=E if WIDTH==889 else BRANCH_DIRTY
  flips=[f'X q{x}'for x in r]
  m=[f'X q{f}']+flips+hmr_chain(r,HELP,lambda a,b:f'CCX q{a} q{b} q{f}')+flips
  cs=[g for x,y in pairs for a,b in zip(x,y)for g in (f'CX q{a} q{b}',f'CCX q{f} q{b} q{a}',f'CX q{a} q{b}')]
  return m+cs+m if WIDTH==889 else m+cs+m+cs
 def S_pair(r,cols,const,pairs):
  # Separate x/balance pairs share one borrowed N-word inverse-XOR cache.
  # Every shear commutes across pairs while cache value is fixed.
  v=affine_inverse(r,cols,const,borrow,None,HELP,dirty,E)
  A=[affine_shear(r,cols,const,y,x,None,HELP)for x,y in pairs]
  H=[affine_shear(borrow,ID,0,x,y,None,HELP)for x,y in pairs]
  aa=[g for seq in A for g in seq];hh=[g for seq in H for g in seq]
  return aa+v+hh+v+hh+aa
 def scalar_group(r,cols,const,pairs,inv=False):
  # Only ID (possibly zero) and norm t²+t+c (always nonzero for irreducible
  # quadratic) are used. Assert latter's unit property on entire field.
  always=cols!=ID or const!=0
  if always:
   assert all((gf(t,t)^t^const)!=0 for t in range(4096))
  sw=unit_swap(r,pairs,always)
  ss=S_pair(r,cols,const,pairs)
  return ss+sw if inv else sw+ss
 core=[]
 for op in ops:
  if op[0]=='SH':core+=affine_shear(*op[1:],None,HELP)
  elif op[0]=='SWAPS':core+=emit_op(op,None,HELP,borrow,dirty,E)
  elif op[0]=='PAIR':
   _,r,x,y=op;core+=scalar_group(r,ID,0,[(x,BAL),(y,TMP)],inverse)
  else:
   _,r,x,cols,const,inv=op
   core+=scalar_group(r,cols,const,[(x,BAL)],inv^inverse)
 return [f'X q{ctrl}']+mark+rz+(pz+core if inverse else core+pz[::-1])+rz[::-1]+mark+[f'X q{ctrl}']


# First benchmark exact quadratic residual multiplier on packed actual bank.
# Window positions from the actual host polynomial reconstruction, with all
# nonparticipating 71-word bank bits kept arbitrary and restored.
def host_fields(i,lane):
 m=actual_mid[:,lane];n=[H[16],1,1];d=[word(actual_mid,k,lane)for k in (768,804,828,780)]
 for j in reversed(range(i+1,32)):
  p=[word(actual_mid,24*j,lane),word(actual_mid,24*j+12,lane)]
  n,d=d,padd(pmul([H[nodes[j]],1,1],n),pmul(p,d))
 p=[word(actual_mid,24*i,lane),word(actual_mid,24*i+12,lane)]
 return n,d,p
actual_mid=read(run(mid_r4,source,202612312166))
rng=np.random.default_rng(202612312167)
def bank_state(i):
 N=34-i;D=35-i;p0=word_at(2*i);p1=word_at(2*i+1);n=[word_at(2*(i+1)+j)for j in range(N)];d=[word_at(2*(i+1)+N+j)for j in range(D)]
 assert (2*(i+1)+N+D)==71
 chosen=[lane for lane in range(source.shape[1])if actual_mid[883,lane]]
 K=len(chosen)+256;state=rng.integers(0,2,(878,K),dtype=np.uint8).astype(bool);state[BANK_SEL,:len(chosen)]=True
 def put(w,v,lane):state[w,lane]=[(v>>j)&1 for j in range(12)]
 for z,lane in enumerate(chosen):
  N0,D0,P0=host_fields(i,lane)
  for w,v in zip(n,N0):put(w,v,z)
  for w,v in zip(d,D0):put(w,v,z)
  put(p0,P0[0],z);put(p1,P0[1],z)
 for z in range(len(chosen),K):
  # Force exact zero, scalar-only, and nonzero degree-1 residue families
  # independently of high polynomial coefficients.
  R=divq([sum(int(state[q,z])<<j for j,q in enumerate(w))for w in d],H[nodes[i]])[1]
  mode=(z-len(chosen))%8
  if mode<3:
   desired=[0,0]if mode==0 else [1,0]if mode==1 else [0,1]
   for j in range(2):
    old=sum(int(state[q,z])<<k for k,q in enumerate(d[j]));put(d[j],old^R[j]^desired[j],z)
   state[BANK_SEL,z]=True
  elif mode<6:
   desired=[0,0]if mode==3 else [1,0]if mode==4 else [0,1]
   for j in range(2):
    old=sum(int(state[q,z])<<k for k,q in enumerate(d[j]));put(d[j],old^R[j]^desired[j],z)
   state[BANK_SEL,z]=False
 return state,p0,p1,n,d,len(chosen)
def readw(a,w,lane):return sum(int(a[q,lane])<<j for j,q in enumerate(w))
def packw(a,w,value,lane):a[w,lane]=[(value>>i)&1 for i in range(12)]
def simulate(c,s,seed):
 z=km.Simulator(batch_size=s.shape[1],seed=seed,counting_operations=True);z.use_same_registers_as(c)
 z.write_across_shots(km.array([km.q(i)for i in range(878)]),s);z.do(c)
 return z,z.read_across_shots(km.array([km.q(i)for i in range(WIDTH)]))
# Test P<-P*(D mod q) plus zero-safe branch for arbitrary dirty controls.
# First physically isolate actual residual by monic constant division D.
def divbasis(d,c):
 g=[]
 for j in reversed(range(2,len(d))):
  g+=[f'CX q{a} q{b}'for a,b in zip(d[j],d[j-1])]+add_scaled(d[j],d[j-2],c)
 return g
# Exact conditional local bank step. The unit test is computed and
# uncomputed around the quotient/packing groups; no retained history flag.
def unit_mark(r0,r1,target):
 flips=[f'X q{x}'for x in r0+r1]
 return [f'CX q{BANK_SEL} q{target}']+flips+dirty_mcx([BANK_SEL]+r0+r1,target,BAL+TMP[:11])+flips
from poly_batch import install as install_poly
install_poly(globals(),block=8)
last_breakdown={}
def local_step(p0,p1,n,d,c,inverse=False):
 assert len(d)==len(n)+1
 gd=divbasis(d,c);valid=HELP[0];aux=HELP[1:];flag=unit_mark(d[0],d[1],valid)
 # Hoist selector/form cache across the complete polynomial quotient.
 # Bilinear shears commute: every P and D input is unchanged, and
 # target updates are XORs on N. The coherent valid bit is unchanged.
 # Always compute quotient on the global reversible chart. Only the
 # selected legal route claims decoded coefficients; all others inverse restore.
 quotient=interpolated_quotient(p0,p1,d[2:],n,d[1])
 # Each coefficient source bit controls a dual target-vector update.
 # Conjugate fanout by the corresponding target pivot; one nonlinear
 # transvection per source bit, rather than one per nonzero matrix entry.
 words=[p0,p1]+n;pack=[]
 for j in range(2,len(words)):
  for k,a in enumerate(words[j]):
   pivot=words[j-1][k]
   targets=[q for bit,q in enumerate(words[j-2]) if gf(c,1<<k)>>bit&1]
   fan=[f'CX q{pivot} q{q}' for q in targets]
   pack+=fan+([f'CX q{a} q{pivot}']if args.global_chart else [f'CCX q{valid} q{a} q{pivot}'])+fan[::-1]
 mul=quadratic_update(p0,p1,d[0],d[1],c,n[0][:6] if args.gray_inverse else n[0][:2],inverse=inverse,borrow=n[1])
 nt=lambda g:sum(l.startswith(('CCX ','CCZ '))for l in g)
 last_breakdown.update({'quotient_T':nt(quotient),'quadratic_multiplier_T':nt(mul),'linear_pack_T':nt(pack),'division_T':2*nt(gd),'unit_flag_T':0})
 if args.global_chart:
  if inverse:return gd+pack[::-1]+mul+quotient+gd[::-1]
  return gd+quotient+mul+pack+gd[::-1]
 if inverse:return gd+flag+pack[::-1]+flag+mul+flag+quotient+flag+gd[::-1]
 return gd+flag+quotient+flag+mul+flag+pack+flag+gd[::-1]
rows=[]
for i in (0,15,31):
 state,p0,p1,n,d,K=bank_state(i);delta=H[nodes[i]]
 C=bc(local_step(p0,p1,n,d,delta));CI=bc(local_step(p0,p1,n,d,delta,inverse=True))
 fn=OUT/f'local-head-{i}-q{WIDTH}.kmb';C.to_file(str(fn),format='kmb')
 fi=OUT/f'local-head-{i}-q{WIDTH}-inverse.kmb';CI.to_file(str(fi),format='kmb')
 expected=state.copy();unit_cases=zero_cases=reject_cases=0;scalar_cases=0
 for lane in range(state.shape[1]):
  D=[readw(state,w,lane)for w in d];N=[readw(state,w,lane)for w in n]
  R=divq(D,delta)[1];P=[readw(state,p0,lane),readw(state,p1,lane)]
  if state[BANK_SEL,lane]and any(R):
   Y=padd(pmul([delta,1,1],N),pmul(P,D))
   for w,v in zip([p0,p1]+n,Y):packw(expected,w,v,lane)
   unit_cases+=1;scalar_cases+=int(R[1]==0)
  else:
   if args.global_chart:
    Y=padd(pmul([delta,1,1],N),P)
    for w,v in zip([p0,p1]+n,Y):packw(expected,w,v,lane)
   if state[BANK_SEL,lane]:zero_cases+=1
   else:reject_cases+=1
  if lane<K:assert any(R)and state[BANK_SEL,lane]
 for seed in (202612312171,202612312172):
  z,a=simulate(C,state,seed)
  valid_lanes=[j for j in range(state.shape[1])if state[BANK_SEL,j] and any(divq([readw(state,w,j)for w in d],delta)[1])]
  assert np.array_equal(a[:852,valid_lanes],expected[:852,valid_lanes])and np.array_equal(a[876:878],state[876:878])and not a[878:].any()and not z.read_phase_flipped_across_shots().any(),(i,seed,WIDTH)
  # All residual words and selector are restored, including every invalid lane.
  dw=[q for w in d for q in w]+[BANK_SEL]
  assert np.array_equal(a[dw],state[dw]),(i,seed,'restored residual and selector')
  z.do(CI);aa=z.read_across_shots(km.array([km.q(i)for i in range(WIDTH)]))
  assert np.array_equal(aa[:878],state)and not aa[878:].any()and not z.read_phase_flipped_across_shots().any(),(i,seed,'inverse')
  rows.append({'window':i,'seed':seed,'lanes':state.shape[1],'actual_selected':K,'unit_cases':unit_cases,'scalar_cases':scalar_cases,'zero_unit_invertibility_controls':zero_cases,'selector_rejected_invertibility_controls':reject_cases,'value_errors':0,'ancilla_errors':0,'phase_errors':0,'forward_T':int(C.operation_statistics().num_toffoli_like),'inverse_T':int(CI.operation_statistics().num_toffoli_like),'forward_instructions':len(C),'inverse_instructions':len(CI),'sha256':sha(fn),'inverse_sha256':sha(fi)})
  print(rows[-1],flush=True)
(OUT/'local-head-r6-receipt.json').write_text(json.dumps({'passed':True,'scope':'native selected-nonzero residual pivot and evolving balancing-word chart; exact semantic Y=qN+PD on valid selected lanes, all-wire inverse restoration; carry and rejected forward states intentionally unspecified','width':WIDTH,'rows':rows,'lanes':sum(r['lanes']for r in rows),'complete_decoder':False,'admitted':False,'pins':pins},indent=2)+'\n')
# Measure emitted static gate schedule across all 32 positions without
# pretending it has been run as a full decoder. Each local instantiation
# is generated and counted; native statistics at 3 positions crosscheck
# the counting rule. The exact logical word mapping is a permutation.
def layout(i):
 N=34-i;D=35-i;p0=word_at(2*i);p1=word_at(2*i+1);n=[word_at(2*(i+1)+j)for j in range(N)];d=[word_at(2*(i+1)+N+j)for j in range(D)]
 assert (2*(i+1)+N+D)==71
 return p0,p1,n,d
costrows=[]
for i in range(32):
 p0,p1,n,d=layout(i);delta=H[nodes[i]]
 fs=local_step(p0,p1,n,d,delta);fbreak=last_breakdown.copy();bs=local_step(p0,p1,n,d,delta,inverse=True);bbreak=last_breakdown.copy()
 def nt(g):return sum(l.startswith(('CCX ','CCZ '))for l in g)
 cr={'window':i,'forward_T':nt(fs),'inverse_T':nt(bs),'forward_instructions':len(fs),'inverse_instructions':len(bs),'forward_breakdown':fbreak,'inverse_breakdown':bbreak}
 for r in rows:
  if r['window']==i:assert all(cr[k]==r[k]for k in ('forward_T','inverse_T','forward_instructions','inverse_instructions'))
 costrows.append(cr)
cost={'passed':True,'scope':'exact static emitted 32-step head schedule, not full decoder validation; selected bank 71 words +2 carry +2 flags','width':WIDTH,'live_bits':878,'helper_bits':WIDTH-878,'rows':costrows,'forward_T':sum(r['forward_T']for r in costrows),'inverse_T':sum(r['inverse_T']for r in costrows),'retirement_roundtrip_T':27740 if WIDTH==887 else 26228,'direct_point_scan_T':39889956 if WIDTH==887 else 36760620}
cost['shared_reconstruction_roundtrip_T']=cost['forward_T']+cost['inverse_T']+cost['retirement_roundtrip_T']
(OUT/'schedule-r6-receipt.json').write_text(json.dumps(cost,indent=2)+'\n');print('schedule',cost['shared_reconstruction_roundtrip_T'],flush=True)
if not args.compose:
 print('Local and schedule validation complete; full composed path is a separate experimental gate.',flush=True)
 sys.exit(0)
# Compose final three native head replacements in-place using wire-label
# chart transport; exact final locator/evaluator on selected actual lanes,
# exact rejected-lane identity and inverse restoration on all lanes.
import re
def relabel(g,m):return [re.sub(r'\bq(\d+)\b',lambda z:'q'+str(m[int(z[1])]),l)for l in g]
# Materialize every earlier still-live head from the actual prefix.
# Prior R6 composition fixture only initialized head2, leaving head1/head0 random.
start=31
state,p0,p1,n,d,K=bank_state(start);state[BANK_SEL,K:]=False
chosen=[i for i in range(source.shape[1])if actual_mid[883,i]]
assert len(chosen)==K
for lane,k in enumerate(chosen):
 for j in range(start):
  for part in (0,1):
   w=word_at(2*j+part);v=word(actual_mid,24*j+12*part,k)
   state[w,lane]=[(v>>i)&1 for i in range(12)]
mapping=list(range(WIDTH));parts=[];rev_parts=[]
for i in reversed(range(start+1)):
 p0,p1,n,d=layout(i);delta=H[nodes[i]]
 g=local_step(p0,p1,n,d,delta);gi=local_step(p0,p1,n,d,delta,inverse=True)
 parts.append(bc(relabel(g,mapping)));rev_parts.append(bc(relabel(gi,mapping)))
 # Next chart: old D becomes new N, old head + N becomes new D.
 logical=list(range(24*i))+[q for w in d for q in w]+p0+p1+[q for w in n for q in w]+list(range(852,WIDTH))
 assert sorted(logical)==list(range(WIDTH))
 mapping=[mapping[q]for q in logical]
if args.emit_chain:
 chain_dir=OUT/'chain-kmb';chain_dir.mkdir(exist_ok=True)
 manifest=[]
 for j,(c,ci) in enumerate(zip(parts,rev_parts)):
  for forward_,obj,container,prefix_ in ((True,c,parts,'forward'),(False,ci,rev_parts,'inverse')):
   path=chain_dir/f'{prefix_}-{j:02d}.kmb';obj.to_file(str(path),format='kmb')
   readback=km.Circuit.from_file(str(path),format='kmb')
   assert len(readback)==len(obj) and readback.operation_statistics().num_toffoli_like==obj.operation_statistics().num_toffoli_like
   container[j]=readback
   manifest.append({'file':path.name,'sha256':sha(path),'instructions':len(readback),'T_like':int(readback.operation_statistics().num_toffoli_like)})
 (chain_dir/'manifest.json').write_text(json.dumps({'width':WIDTH,'forward_order':list(range(32)),'inverse_order':list(reversed(range(32))),'scope':'32-head evolving carry/selected nonzero reconstruction from host-packed native prefix; rejected opaque forward chart, exact masked-phase inverse; not full decoder','final_physical_mapping':mapping,'files':manifest},indent=2)+'\n')
# After all heads consumed: Nlen=35, Dlen=36, old labels carried by mapping.
final_n=[mapping[q]for q in range(0,420)];final_d=[mapping[q]for q in range(420,852)]
def ux(x):
 u=gf(x,x)
 for j in nodes:u=gf(u,qv(j,x))
 return gf(x,u)
def full_support_poly(w):
 points=[(powgf(2,j),e)for j,e in w];D=[1]
 for x,e in points:D=pmul(D,[x,1])
 N=[0]*35
 for i,(x,e)in enumerate(points):
  term=[gf(e,ux(x))]
  for j,(y,_)in enumerate(points):
   if j!=i:term=pmul(term,[y,1])
  N=padd(N,term)
 return N,D
def field_read(a,qs,lane):return [sum(int(a[q])<<k for k,q in enumerate(qs[j:j+12]))for j in range(0,len(qs),12)]
chain_rows=[]
def replay_chain(state,K,expected_n,expected_d,seed,panel):
 z=km.Simulator(batch_size=state.shape[1],seed=seed,counting_operations=True);z.use_same_registers_as(parts[0])
 z.write_across_shots(km.array([km.q(i)for i in range(878)]),state)
 for c in parts:z.do(c)
 out=z.read_across_shots(km.array([km.q(i)for i in range(WIDTH)]))
 assert not out[878:].any()and not z.read_phase_flipped_across_shots().any()
 if args.global_chart:
  # Rejected route deliberately arbitrary but reversible; only selector
  # must be restored before masked phase, then every wire after inverse.
  assert np.array_equal(out[BANK_SEL],state[BANK_SEL])
 else:assert np.array_equal(out[:878,K:],state[:,K:])
 for lane in range(K):
  assert field_read(out[:,lane],final_n,lane)==expected_n[lane],(panel,lane,'N')
  assert field_read(out[:,lane],final_d,lane)==expected_d[lane],(panel,lane,'D')
 # A selected-only diagonal probe models the fact that rejected
 # chart values are never used for phase. This is not a full scan.
 expected_phase=np.zeros(state.shape[1],dtype=bool)
 if args.global_chart:
  expected_phase=out[BANK_SEL]&out[final_d[0]]
  z.do(bc([f'CZ q{BANK_SEL} q{final_d[0]}']))
 for c in reversed(rev_parts):z.do(c)
 rev=z.read_across_shots(km.array([km.q(i)for i in range(WIDTH)]))
 assert np.array_equal(rev[:878],state)and not rev[878:].any()and np.array_equal(z.read_phase_flipped_across_shots(),expected_phase)
 chain_rows.append({'panel':panel,'seed':seed,'lanes':state.shape[1],'actual_final_locator_evaluator_exact':K,'rejected_identity':state.shape[1]-K if not args.global_chart else 0,'rejected_exact_chart_and_masked_phase_roundtrip':state.shape[1]-K if args.global_chart else 0,'value_errors':0,'ancilla_errors':0,'phase_errors':0})
 print('chain panel',chain_rows[-1],flush=True)
expected_n=[];expected_d=[]
for k in chosen:
 N,D=full_support_poly(words[k]);lead=fixtures[k]['normalized_terminal_jet_and_determinant']['leading_D35']
 expected_n.append([gf(v,lead)for v in N]);expected_d.append([gf(v,lead)for v in D])
for seed in (202612312181,202612312182):replay_chain(state,K,expected_n,expected_d,seed,'frozen')
# Fresh independently selected orbit shifts. Preserve every selector admission;
# no postselection using expected output or intermediate nonunit status.
fresh_mid=read(run(mid_r4,fresh_seam,202612311879))
selected=np.flatnonzero(fresh_mid[883]).tolist()
assert selected
frng=np.random.default_rng(202612311880);fresh_state=frng.integers(0,2,(878,len(orbit_labels)),dtype=np.uint8).astype(bool)
fresh_state[BANK_SEL,:]=False
fresh_state[BANK_SEL,:len(selected)]=True
fresh_en=[];fresh_ed=[];nonunits=[]
for lane,k in enumerate(selected):
 for j in range(32):
  for part in (0,1):
   w=word_at(2*j+part);v=word(fresh_mid,24*j+12*part,k)
   fresh_state[w,lane]=[(v>>i)&1 for i in range(12)]
 n=[H[16],1,1];d=[word(fresh_mid,z,k)for z in (768,804,828,780)]
 p0,p1,ns,ds=layout(31)
 for w,v in zip(ns,n):fresh_state[w,lane]=[(v>>i)&1 for i in range(12)]
 for w,v in zip(ds,d):fresh_state[w,lane]=[(v>>i)&1 for i in range(12)]
 for j in reversed(range(32)):
  p=[word(fresh_mid,24*j,k),word(fresh_mid,24*j+12,k)]
  if not any(divq(d,H[nodes[j]])[1]):nonunits.append((k,j))
  n,d=d,padd(pmul([H[nodes[j]],1,1],n),pmul(p,d))
 N,D=full_support_poly(new_words[k]);lead=d[-1]
 assert n==[gf(v,lead)for v in N] and d==[gf(v,lead)for v in D],(k,'fresh host')
 fresh_en.append([gf(v,lead)for v in N]);fresh_ed.append([gf(v,lead)for v in D])
assert not nonunits,nonunits
for seed in (202612311881,202612311882):replay_chain(fresh_state,len(selected),fresh_en,fresh_ed,seed,'fresh-orbit')
chain={'passed':True,'scope':'native 32-head evolving carry/global packing chart, exact selected final N/D and rejected reversible masked phase roundtrip; not a full decoder scan' if args.global_chart else 'native 32-head composed shared bank from actual terminal coefficients and all live heads, exact final locator/evaluator and inverse; not a full decoder scan','width':WIDTH,'steps':list(reversed(range(start+1))),'rows':chain_rows,'lanes':sum(r['lanes']for r in chain_rows),'fresh_orbit_prefix_lanes':len(orbit_labels),'fresh_selector_admitted':len(selected),'fresh_selector_refused':len(orbit_labels)-len(selected),'forward_T':sum(int(c.operation_statistics().num_toffoli_like)for c in parts),'inverse_T':sum(int(c.operation_statistics().num_toffoli_like)for c in rev_parts)}
(OUT/'chain-r6-receipt.json').write_text(json.dumps(chain,indent=2)+'\n');print('chain',chain,flush=True)
