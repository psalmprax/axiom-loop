"""AXIOM-NEXUS R3: literal 887Q terminal-to-point locator/evaluator query.

Use an archived, hash-pinned R2 selected terminal component, then evaluate one
homogeneous rational pair in-place, exactly reverse, and restore the old seam.
This is a root-membership diagnostic phase, NOT amplitude recovery or full scan.
"""
from pathlib import Path
import argparse, hashlib, json, mmap, struct, tempfile, zipfile, collections
import numpy as np
import sys
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('assets',type=Path)
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args()
A=args.assets.resolve();OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={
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
def mark(d):
 flips=[f'X q{x}' for x in d]
 return flips+dirty_mcx(d,881,list(range(840,850)))+flips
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
rng=np.random.default_rng(202612311556);rnd=rng.integers(0,2,(864,1024),dtype=np.uint8).astype(bool);rnd[768:792,:512]=False
for j in range(256,512):rnd[(j%32)*24:(j%32+1)*24,j]=False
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
rows=[];cost=[]
for x in points:
 ev,n,d=evaluation(x);zmark=mark(d)
 local=circuit(ev+zmark+['CZ q883 q881']+zmark[::-1]+ev[::-1])
 comp=circuit(forward+ev+zmark+['CZ q883 q881']+zmark[::-1]+ev[::-1]+reverse)
 mid_query=circuit(forward+ev)
 neg=circuit(forward+ev+zmark+zmark[::-1]+ev[::-1]+reverse)
 assert all(c.num_qubits==887 for c in (comp,mid_query,neg))
 fn=OUT/f'point-{x}-roundtrip.kmb';comp.to_file(str(fn),format='kmb')
 cost.append({'point':x,'width':comp.num_qubits,'incremental_T':int(local.operation_statistics().num_toffoli_like),'incremental_instructions':len(local),'roundtrip_T':int(comp.operation_statistics().num_toffoli_like),'roundtrip_instructions':len(comp),'sha256':sha(fn)})
 for name,s in [('actual54',source),('dirty1024',rnd)]:
  for seed in [202612311701,202612311702]:
   m=read(run(mid,s,seed));z=run(mid_query,s,seed);a=read(z)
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
   expected_phase=m[883]&(ex[:,1]==0)
   z=run(comp,s,seed);a=read(z);ve=int((a[:864]^s).any(axis=0).sum());ae=int(a[864:].any(axis=0).sum());pe=int((z.read_phase_flipped_across_shots()^expected_phase).sum());assert not(ve or ae or pe)
   z=run(neg,s,seed);omitted=int((z.read_phase_flipped_across_shots()^expected_phase).sum());assert omitted==int(expected_phase.sum())
   r=dict(point=x,panel=name,seed=seed,lanes=s.shape[1],independent_support_checks=actual_count,actual_positive_roots=actual_positives,selected=int(m[883].sum()),phase_positives=int(expected_phase.sum()),omitted_phase_detected=omitted,value_errors=ve,ancilla_errors=ae,phase_errors=pe)
   rows.append(r);print(r,flush=True)
# 4095-point direct path repeats query only after one selector construction.
# This is pricing an unrolled diagnostic scan, not a phase-correct decoder.
perpoint=cost[-1]['incremental_T']
assert all(r['incremental_T']==perpoint for r in cost)
result=dict(passed=True,scope='Literal 887Q homogeneous point N(x),D(x) evaluator and selected root-membership phase; original seam restored. No amplitude recovery, no closing replacement, no full decoder score.',complete_decoder=False,admitted=False,width=887,pins=pins,points=points,point_selection='0/1 predetermined; two positive points from archived supports, not blind generalization',cost=cost,rows=rows,total_lanes=sum(r['lanes']for r in rows),actual_support_checks=sum(r['independent_support_checks']for r in rows),actual_positive_root_checks=sum(r['actual_positive_roots']for r in rows),omissions_detected=sum(r['omitted_phase_detected']for r in rows),direct_scan_diagnostic_T=19872+4095*perpoint)
(OUT/'terminal-point-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
