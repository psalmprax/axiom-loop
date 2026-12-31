"""Literal native 887Q joint query: projected history, borrowed endpoints, normalized jets,
terminal coefficient linear adapter, unit predicate, selected diagnostic parity, exact cleanup.
No complete decoder, no D35 guard or branch-swapped closing path.
"""
from pathlib import Path
import hashlib,json,sys,struct,mmap,re,tempfile,zipfile,os
import numpy as np
P=Path(__file__).resolve().parent
OUT=Path(os.environ.get('NEXUS_QUANTUM_OUTPUT',str(P))).resolve();OUT.mkdir(parents=True,exist_ok=True)
A=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P/'assets'
LEADING=len(sys.argv)>2 and sys.argv[2]=='leading'
TAG='joint887-full-selector' if LEADING else 'joint887-selected-terminal'
sys.path[:0]=[str(A/'contest/contest/kickmix'),str(A/'contest/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
N=A/'components/trillion2-native';W=A/'components/trillion2-width'
F=km.GF2Field(12)
sha=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
def ops(path,offset=0,guard=False):
 c=km.Circuit.from_file(str(path),format='kmb')
 with tempfile.TemporaryDirectory() as d:
  f=Path(d)/'c.kmx';c.to_file(str(f));ls=[x for x in f.read_text().splitlines() if not x.startswith(('APPEND_TO_REGISTER','REGISTER'))]
 if guard:
  assert ls[-1]=='Z q864';ls.pop()
 return [re.sub(r'\bb(\d+)\b',lambda m:'b'+str(offset+int(m[1])),l) for l in ls],c
# Isomorphic linear coefficient map d0=c*u0,d1=u0+c*u1,d2=v0+v1,d3=v0.
C=2048^32^F.mul(32,32)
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
u0=list(range(768,780));u1=list(range(804,816));v0=list(range(780,792));v1=list(range(828,840))
cols=[F.mul(C,1<<j) for j in range(12)]
adapt=[f'CX q{a} q{b}' for a,b in zip(u0,u1)] # do after scaling u1 but before scaling u0
adapt=linear(u1,cols)+adapt+linear(u0,cols)+[f'CX q{a} q{b}' for a,b in zip(v0,v1)] # d2 stored v1,d3 stored v0
# Exact unit predicate computed with shared clean ladder. two flags are nonzero predicates.
def nonzero(start,t):
 q=list(range(start,start+12));a=list(range(865,875));g=[f'X q{x}' for x in q];chain=[f'CCX q{q[0]} q{q[1]} q{a[0]}']+[f'CCX q{a[i-1]} q{q[i+1]} q{a[i]}' for i in range(1,10)];return g+chain+[f'CCX q{a[-1]} q{q[-1]} q{t}']+chain[::-1]+g+[f'X q{t}']
# XOR flag compute, all inputs restored. Uncompute gate list reversed.
zA=nonzero(792,885);zB=nonzero(816,886)
units=zA+zB+['CCX q885 q886 q884','CCX q864 q884 q883','CCX q885 q886 q884']+zB[::-1]+zA[::-1]
# Full selection variant: exact leading coefficient of reconstructed denominator.
# Retain known v0 in its existing word; reconstruct n,d using one 12-bit clean word.
# Rank-42 multiplication is independently checked on the complete bilinear basis.
lead=[]
if LEADING:
 with zipfile.ZipFile(N/'arithmetic.zip') as ar:
  terms=[tuple(map(int,l.split())) for l in ar.read('arithmetic/field42.txt').decode().splitlines() if l.strip()]
 assert len(terms)==42
 for i in range(12):
  for j in range(12):
   x=0
   for a,b,w in terms:
    if (a>>i)&(b>>j)&1:x^=w
   assert x==F.mul(1<<i,1<<j)
 def parity_frame(w,mask):
  ids=[q for i,q in enumerate(w) if mask>>i&1];p=ids[0];return p,[f'CX q{q} q{p}' for q in ids[1:]]
 def product_into(a,b,t):
  gates=[]
  for ma,mb,mt in terms:
   pa,ga=parity_frame(a,ma);pb,gb=parity_frame(b,mb);ids=[q for i,q in enumerate(t) if mt>>i&1];pt=ids[0];gt=[f'CX q{pt} q{q}' for q in ids[1:]]
   gates+=ga+gb+gt+[f'CCX q{pa} q{pb} q{pt}']+gt[::-1]+gb[::-1]+ga[::-1]
  return gates
 def dirty_mcx(C,t,dirty):
  d=dirty[:len(C)-2];chain=[f'CCX q{C[0]} q{C[1]} q{d[0]}']+[f'CCX q{C[i+2]} q{d[i]} q{d[i+1]}' for i in range(len(C)-3)]
  root=f'CCX q{C[-1]} q{d[-1]} q{t}'
  return chain[1:]+[root]+chain[1:][::-1]+chain+[root]+chain[::-1]
 n=list(range(865,877));d=v0;rec=[f'X q{n[0]}']
 for i in reversed(range(32)):
  rec+=product_into(list(range(i*24+12,i*24+24)),d,n);n,d=d,n
 assert d==v0
 flips=[f'X q{x}' for x in d]
 z=flips+dirty_mcx(d,882,list(range(840,850)))+flips+['X q882']
 lead=rec+z+rec[::-1]
 units=zA+zB+['CCX q885 q886 q884','CCX q864 q882 q881','CCX q881 q884 q883','CCX q864 q882 q881','CCX q885 q886 q884']+zB[::-1]+zA[::-1]
# Four terminal coefficients tested jointly with selected parity, not unguarded.
selected_probe=[f'CZ q883 q{x}' for x in (768,773,804,809,828,834,780,785)]
g,cg=ops(W/'actual864-path-projected12-width887-forward-reorder1.kmb',guard=True)
e,ce=ops(N/'endpoint-borrowed32-forward.kmb',10);en,cen=ops(N/'endpoint-borrowed32-reverse.kmb',20)
f,cf=ops(N/'endpoint-normalize63-forward.kmb',30);fn,cfn=ops(N/'endpoint-normalize63-reverse.kmb',30+cf.num_bits)
gn,cgn=ops(W/'actual864-path-projected12-width887-forward-reorder1.kmb',30+cf.num_bits+cfn.num_bits,guard=True)
header=[f'APPEND_TO_REGISTER q{i} r0' for i in range(887)]+['REGISTER r0']
def circuit(ls):return km.Circuit('\n'.join(header+ls))
forward=g+e+f+adapt+lead+units
reverse=units[::-1]+lead[::-1]+adapt[::-1]+fn+en+gn
comp=circuit(forward+selected_probe+reverse);mid=circuit(forward);neg=circuit(forward+reverse)
assert comp.num_qubits==887 and mid.num_qubits==887
comp.to_file(str(OUT/(TAG+'-roundtrip.kmb')),format='kmb');mid.to_file(str(OUT/(TAG+'-forward.kmb')),format='kmb')
# Original prefix: extract bytes at the exact previously verified balanced KMB boundary.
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
raw=A/'f1cost52.kmb';assert sha(raw)=='2279b0f8f7162783ef23529f09a835bb1938127480e743aaea6164a151b36060'
fp=A/'narrow/narrow-delivery/chart/frozen.npz';assert sha(fp)=='feda2c581a0443f4f2de2c90d53dd388b817c8331fe3a4351dfff9f56766b523';frozen=np.load(fp)
fixtures=json.loads((A/'strict-native-fixture-receipt.json').read_text())['rows'];ss=[];bb=[]
for r in fixtures:
 ix,t=r['source'],r['shift'];ss.append([F.mul(int(s),F.pow(2,(t*j)%4095)) for j,s in enumerate(frozen['syndrome'][ix],1)]);bb.append(np.roll(frozen['mask'][ix],t))
ss=np.array(ss);bb=np.array(bb);spec=off.ProblemSpecDQI.benchmark_instance()
with tempfile.TemporaryDirectory() as d:pre=prefix(raw,Path(d)/'prefix.kmb',15220793)
q,b,anc=off.validate_registers(pre,spec);q=km.array(q);b=km.array(b);sim=km.Simulator(batch_size=len(fixtures),seed=202612311555);sim.use_same_registers_as(pre);sim.write_across_shots(q,off.to_bits(ss,12));sim.write_across_shots(b,off.to_bits(bb,12));sim.do(pre)
source=sim.read_across_shots(km.array([km.q(i) for i in range(864)]));assert not sim.read_across_shots(km.array([km.q(i) for i in range(864,pre.num_qubits)])).any()
# Run exact actual captured 54 seam states and synthetic dirty legal/false patterns.
plan=json.loads((W/'projection-plan.json').read_text())['variants']['12'];mask=[r['bits'] for r in plan];rng=np.random.default_rng(202612311556);rnd=rng.integers(0,2,(864,1024),dtype=np.uint8).astype(bool);rnd[768:792,:512]=False
for j in range(256,512):rnd[(j%32)*24:(j%32+1)*24,j]=False
# Ensure additional selected states; reject zero endpoint flags through actual intermediate data, not truth labels.
q864=km.array([km.q(i) for i in range(864)]);qa=km.array([km.q(i) for i in range(887)])
def word(state,start,lane):return sum(int(state[start+i,lane])<<i for i in range(12))
def phase_for(state):return state[883]&np.logical_xor.reduce(state[[768,773,804,809,828,834,780,785]],axis=0)
def run(c,s,seed):
 z=km.Simulator(batch_size=s.shape[1],seed=seed,counting_operations=True);z.use_same_registers_as(c);z.write_across_shots(q864,s);z.do(c);return z
rows=[]
for name,s in [('actual54',source),('dirty1024',rnd)]:
 for seed in [202612311557,202612311558]:
  x=run(mid,s,seed);m=x.read_across_shots(qa);pred=np.all([s[i*24+np.array(bits)].any(axis=0) for i,bits in enumerate(mask)],axis=0)&~s[768:792].any(axis=0);unit=m[792:804].any(axis=0)&m[816:828].any(axis=0)
  lead_expected=np.ones(s.shape[1],dtype=bool)
  if LEADING:
   for lane in range(s.shape[1]):
    n,d=1,word(m,780,lane)
    for i in reversed(range(32)):n,d=d,n^F.mul(word(s,24*i+12,lane),d)
    lead_expected[lane]=bool(d)
    if name=='actual54' and fixtures[lane]['admitted']:assert d==fixtures[lane]['normalized_terminal_jet_and_determinant']['leading_D35'],(lane,d)
   assert np.array_equal(m[882],lead_expected)
  assert np.array_equal(m[864],pred) and np.array_equal(m[883],pred&unit&lead_expected) and not m[865:882 if LEADING else 883].any() and not m[884:].any() and not x.read_phase_flipped_across_shots().any()
  checked=0
  if name=='actual54':
   for i,r in enumerate(fixtures):
    assert bool(m[883,i])==r['admitted'],(i,r['admitted'])
    if r['admitted']:
     v=r['normalized_terminal_jet_and_determinant'];ex=(F.mul(C,v['u0']),v['u0']^F.mul(C,v['u1']),v['d2'],v['d3']);got=tuple(word(m,k,i) for k in (768,804,828,780));assert got==ex,(i,got,ex);checked+=1
  z=run(comp,s,seed);a=z.read_across_shots(qa);ve=int((a[:864]^s).any(axis=0).sum());ae=int(a[864:].any(axis=0).sum());pe=int((z.read_phase_flipped_across_shots()^phase_for(m)).sum());assert not(ve or ae or pe)
  t=run(neg,s,seed);tamper=int((t.read_phase_flipped_across_shots()^phase_for(m)).sum());assert tamper>0
  rows.append(dict(panel=name,lanes=s.shape[1],seed=seed,selected=int(m[883].sum()),coefficients_checked=checked,value_errors=ve,ancilla_errors=ae,phase_errors=pe,omitted_probe_detected=tamper))
  print(rows[-1],flush=True)
r=dict(scope='887Q literal conservative projected-history + endpoint-unit + exact D35 selector, terminal coefficients and inverse cleanup; no closing replacement; diagnostic phase only' if LEADING else '887Q literal selected-terminal computation + inverse cleanup on actual prefix and dirty controls; no D35 guard or closing replacement; diagnostic phase only',leading_D35_included=LEADING,leading_multiplication_rank=42 if LEADING else None,width=887,static_T=int(comp.operation_statistics().num_toffoli_like),instructions=len(comp),forward_T=int(mid.operation_statistics().num_toffoli_like),forward_instructions=len(mid),rows=rows,coefficient_map='d0=c*u0,d1=u0+c*u1,d2=v0+v1,d3=v0',coefficient_c=C,complete_decoder=False,admitted=False,sha256=sha(OUT/(TAG+'-roundtrip.kmb')),forward_sha256=sha(OUT/(TAG+'-forward.kmb')),raw_sha256=sha(raw),prefix_cut=15220793,total_lanes=sum(x['lanes'] for x in rows))
(OUT/(TAG+'-receipt.json')).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
