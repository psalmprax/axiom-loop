"""Independent dense Clifford-state trajectory oracle, followed by arbitrary-int mass DP."""
import ctypes as C,pathlib,random,json,hashlib,math,time,argparse
import numpy as np
D=pathlib.Path(__file__).resolve().parents[1];arg=argparse.ArgumentParser();arg.add_argument('--library',type=pathlib.Path,required=True);arg.add_argument('--output',type=pathlib.Path,required=True);args=arg.parse_args();lib=C.CDLL(str(args.library.resolve()));U=C.c_uint32;V=C.c_uint64;B=C.c_uint8
class W(C.Structure):_fields_=[('lo',V),('hi',V)]
class R(C.Structure):_fields_=[(x,U) for x in ('version','qubits','gates','measurements','detector_bits','logical_bits','locations','alts','states','syndromes','support','ideal_check_mask','selected_visits','dense_visits','selected_transitions','dense_transitions','grouped_terms','noisy_locations')]+[('reserved',U*2),('denominator',W),('failure',W),('mass_hash',V),('decision_hash',V),('source_hash',V),('catalog_hash',V)]
class Loc(C.Structure):_fields_=[('offset',U),('len',U),('denominator',V)]
class Alt(C.Structure):_fields_=[('mask',U),('reserved',U),('weight',V)]
assert C.sizeof(R)==144
lib.nx_qeccircuit_eval.argtypes=[C.c_char_p,U,C.c_void_p,U,C.POINTER(R),C.POINTER(B),U];lib.nx_qeccircuit_eval.restype=C.c_int32
work=(V*35328)();r=R();dec=(B*2048)();FNV=14695981039346656037

def fnv(data):
 h=FNV
 for v in data:h=((h^v)*1099511628211)&((1<<64)-1)
 return h

def val(w):return w.lo+(w.hi<<64)
def gate(op,a,b=-1,den=1,w=0):return (op,a,b,den,w)
def source(q,d,l,gates,checks):
 return ('qeccircuit '+f'{q} {len(gates)} {d} {l}\n'+'\n'.join(' '.join(map(str,[op,a]+([b] if op in ('CX','CZ') else [])+[den,w])) for op,a,b,den,w in gates)+'\n'+' '.join(map(str,checks))+'\n').encode()
# Actual dense statevector branches. No Pauli frame, tableau, syndrome graph or native propagation reused.
def simulate(q,gates,fault=None):
 dim=1<<q;idx=np.arange(dim);bits=[(idx>>i)&1 for i in range(q)];v=np.zeros(dim,dtype=np.complex128);v[0]=1;branches=[(v,0)];m=0
 for j,(op,a,b,_,_) in enumerate(gates):
  new=[];aa=1<<a;bb=1<<b if b>=0 else 0
  for v,rec in branches:
   if op=='H':u=(np.where(bits[a]==0,1,-1)*v+v[idx^aa])/np.sqrt(2);new.append((u,rec))
   elif op=='S':new.append((v*np.where(bits[a]==0,1,1j),rec))
   elif op=='CX':new.append((v[idx^(bits[a]*bb)],rec))
   elif op=='CZ':new.append((v*np.where(bits[a]*bits[b]==0,1,-1),rec))
   elif op=='I':new.append((v,rec))
   elif op in ('M','R'):
    for k in (0,1):
     u=v*(bits[a]==k);prob=float(np.vdot(u,u).real)
     if prob>1e-13:
      if op=='R' and k:u=u[idx^aa]
      new.append((u,rec|(k<<m) if op=='M' else rec))
   else:raise ValueError(op)
  if fault is not None and j==fault[0]:
   typ=fault[1];alter=[]
   for v,rec in new:
    if op=='M':alter.append((v,rec^(1<<m)));continue
    if op=='R':v=v[idx^aa]
    else:
     for qq,pp in ((a,typ&3),(b,typ>>2)) if op in ('CX','CZ') else ((a,typ),):
      if pp&2:v=v*np.where(bits[qq]==0,1,-1)
      if pp&1:v=v[idx^(1<<qq)]
    alter.append((v,rec))
   new=alter
  branches=new
  if op=='M':m+=1
  if len(branches)>1024:raise RuntimeError('dense branch budget')
 assert abs(sum(np.vdot(v,v).real for v,_ in branches)-1)<1e-9
 return {rec for v,rec in branches if np.vdot(v,v).real>1e-13},m

def parity(rec,checks):return sum(((rec&x).bit_count()&1)<<j for j,x in enumerate(checks))
def mass_dp(d,l,locs):
 m={0:1};den=1
 for q,alts in locs:
  den*=q;options={0:q-sum(w for _,w in alts)}
  for mask,w in alts:options[mask]=options.get(mask,0)+w
  n={}
  for a,v in m.items():
   for b,x in options.items():
    if x:n[a^b]=n.get(a^b,0)+v*x
  m=n
 assert sum(m.values())==den;synd=1<<d;states=1<<(d+l);out=[m.get(i,0) for i in range(states)];decs=[];success=0
 for j in range(synd):
  vals=[out[j|(k<<d)] for k in range(1<<l)];a=max(vals);decs.append(vals.index(a));success+=a
 return den,den-success,out,decs
rows=[];faults=mass_count=decision_count=wide=0
locs_native=(Loc*64).from_buffer(work);alts_native=(Alt*960).from_buffer(work,64*16)

def check(q,d,l,gates,checks,kind):
 global faults,mass_count,decision_count,wide
 s=source(q,d,l,gates,checks);ideal,m=simulate(q,gates);base={parity(rec,checks) for rec in ideal};assert len(base)==1,(kind,base);base=base.pop();catalog=[];provenance=bytearray();opcodes={'H':1,'S':2,'CX':3,'CZ':4,'I':5,'R':6,'M':7};rec_idx=0
 for j,(op,a,b,den,w) in enumerate(gates):
  count=15 if op in ('CX','CZ') else 3 if op in ('H','S','I') else 1
  alts=[]
  if w:
   for k in range(1,count+1):
    rset,_=simulate(q,gates,(j,k));masks={parity(v,checks)^base for v in rset};assert len(masks)==1,(kind,j,k,masks);alts.append((masks.pop(),w))
  catalog.append((den if w else 1,alts));provenance.extend(j.to_bytes(4,'little'));provenance.extend(bytes([opcodes[op],a,b if b>=0 else 0,rec_idx if op=='M' else 0]));provenance.extend(den.to_bytes(8,'little'));provenance.extend(w.to_bytes(8,'little'));provenance.extend((den if w else 1).to_bytes(8,'little'));provenance.extend(len(alts).to_bytes(4,'little'))
  for mask,ww in alts:provenance.extend(mask.to_bytes(4,'little'));provenance.extend(ww.to_bytes(8,'little'))
  if op=='M':rec_idx+=1
 C.memset(C.byref(r),0xa5,C.sizeof(r));C.memset(dec,0xa5,C.sizeof(dec));status=lib.nx_qeccircuit_eval(s,len(s),work,C.sizeof(work),C.byref(r),dec,len(dec));assert status==0,(kind,status,s)
 assert r.ideal_check_mask==base and r.catalog_hash==fnv(provenance) and r.measurements==m;off=0
 for j,(den,alts) in enumerate(catalog):
  assert (locs_native[j].offset,locs_native[j].len,locs_native[j].denominator)==(off,len(alts),den)
  assert [(alts_native[i].mask,alts_native[i].weight) for i in range(off,off+len(alts))]==alts,(kind,j,alts,[(alts_native[i].mask,alts_native[i].weight) for i in range(off,off+len(alts))]);off+=len(alts)
 den,fail,o,ds=mass_dp(d,l,catalog);assert val(r.denominator)==den and val(r.failure)==fail and r.source_hash==fnv(s) and r.mass_hash==fnv(b''.join(v.to_bytes(16,'little') for v in o)) and r.decision_hash==fnv(bytes(ds)) and list(dec[:len(ds)])==ds and all(v==0xa5 for v in dec[len(ds):])
 # Inspect BOTH actual 128-bit native joint distributions, not merely hashes.
 selected_base=(64*16+960*16)//8;dense_base=selected_base+8192*2
 for j in (selected_base,dense_base):assert [int(work[j+2*i])+(int(work[j+2*i+1])<<64) for i in range(len(o))]==o
 faults+=off;mass_count+=len(o);decision_count+=len(ds);wide+=den>2**64-1
 rows.append({'kind':kind,'qubits':q,'gates':len(gates),'measurements':m,'d':d,'l':l,'faults':off,'ideal_mask':base,'denominator':str(den),'failure':str(fail),'selected_visits':r.selected_visits,'dense_visits':r.dense_visits,'source_sha256':hashlib.sha256(s).hexdigest(),'catalog_hash':r.catalog_hash,'mass_hash':r.mass_hash,'decision_hash':r.decision_hash})

# Repeated Z and X stabilizer extraction on 2/3 data, one resettable ancilla.
# Per gate noises selected deterministically to keep denominator within u128.
for basis in ('Z','X'):
 for data in (2,3):
  for rounds in (1,2,3):
   q=data+1;anc=data;g=[];checks=[];prev={};record=0
   if basis=='X':g.extend(gate('H',i) for i in range(data))
   for t in range(rounds):
    for i in range(data-1):
     g.append(gate('R',anc,den=100,w=1) if t==0 else gate('R',anc))
     if basis=='X':g.append(gate('H',anc,den=100,w=1) if t==0 and i==0 else gate('H',anc))
     for u in (i,i+1):
      a,b=(anc,u) if basis=='X' else (u,anc);g.append(gate('CX',a,b,den=100,w=1) if t==0 else gate('CX',a,b))
     if basis=='X':g.append(gate('H',anc))
     g.append(gate('M',anc,den=100,w=1));mask=1<<record;checks.append(mask^prev.get(i,0));prev[i]=mask;record+=1
    g.append(gate('I',t%data,den=100,w=1))
   if basis=='X':g.extend(gate('H',i) for i in range(data))
   logical=1<<record
   for i in range(data):g.append(gate('M',i,den=100,w=1));record+=1
   check(q,len(checks),1,g,checks+[logical],f'{basis}-repetition-{data}data-{rounds}rounds')
# Nonzero ideal parity, both X supports through CZ, reset erasure, repeated readout,
# phase-sensitive deterministic/random parities. Includes final H basis rotation.
check(1,0,1,[gate('H',0,den=10,w=1),gate('S',0,den=10,w=1),gate('S',0,den=10,w=1),gate('H',0),gate('M',0,den=10,w=1)],[1],'nonzero_ideal_phase')
check(2,1,1,[gate('H',0),gate('H',1),gate('CZ',0,1,den=20,w=1),gate('H',0),gate('M',0,den=10,w=1),gate('M',1,den=10,w=1),gate('R',1),gate('M',1)],[3,4],'graph_stabilizer')
check(2,0,1,[gate('H',0),gate('M',0,den=10,w=1),gate('M',0,den=10,w=1)],[3],'random_correlated_measurement')
check(2,0,1,[gate('H',0),gate('CX',0,1,den=20,w=1),gate('R',0,den=10,w=1),gate('M',0,den=10,w=1)],[1],'entangled_reset')
# Fresh randomized Clifford circuits: independently discover only deterministic
# parity masks from exact ideal branch support; random unsupported checked below.
rng=random.Random(920270111)
for i in range(96):
 q=rng.randrange(1,5);g=[]
 for j in range(rng.randrange(5,13)):
  op=rng.choice(['H','S','I','R','M']+(['CX','CZ'] if q>1 else []));a=rng.randrange(q);b=rng.choice([z for z in range(q) if z!=a]) if op in ('CX','CZ') else -1;den=25;w=rng.randrange(2);g.append(gate(op,a,b,den,w))
 g.extend([gate('R',0,den=25,w=1),gate('M',0,den=25,w=1)])
 records,m=simulate(q,g);valid=[]
 for mask in range(1,1<<m):
  if len({(rec&mask).bit_count()&1 for rec in records})==1:valid.append(mask)
 assert valid;rng.shuffle(valid);n=min(len(valid),rng.randrange(1,5));l=1;d=n-l;check(q,d,l,g,valid[:n],'random_clifford')
# Native boot fixture exactly (12 noisy locations). Independent oracle for
# every single physical Pauli/readout alternative and all joint masses.
fixture=[gate('R',2,den=100,w=1),gate('CX',0,2,100,1),gate('CX',1,2,100,1),gate('M',2,den=100,w=1),gate('I',0,den=100,w=1),gate('R',2,den=100,w=1),gate('CX',0,2,100,1),gate('CX',1,2,100,1),gate('M',2,den=100,w=1),gate('I',1,den=100,w=1),gate('M',0,den=100,w=1),gate('M',1,den=100,w=1)]
assert source(3,2,1,fixture,[1,3,4])==(D/'example.qec').read_bytes();check(3,2,1,fixture,[1,3,4],'boot_fixture')
# Three explicit Z-stabilizer rounds on four data, plus terminal parity,
# independent multi-logical checks and a nontrivial high-dimensional table.
g=[];checks=[];prev={};record=0
for t in range(3):
 for i in range(3):
  g.extend([gate('R',4),gate('CX',i,4,50,1) if t==0 else gate('CX',i,4),gate('CX',i+1,4),gate('M',4,den=50,w=1)])
  mask=1<<record;checks.append(mask^prev.get(i,0));prev[i]=mask;record+=1
 g.append(gate('I',t,den=50,w=1))
for i in range(4):g.append(gate('M',i));record+=1
check(5,9,3,g,checks+[(1<<9),(1<<10),(1<<11)],'four_data_three_rounds_full12bits')
# Separate simultaneously admissible X and Z logical readouts on disjoint data.
check(2,0,2,[gate('H',1),gate('I',0,den=100,w=1),gate('I',1,den=100,w=1),gate('M',0,den=100,w=1),gate('H',1),gate('M',1,den=100,w=1)],[1,2],'separate_x_z_logicals')
# All 64 measurement records: exercise the top valid u64 bit.
check(1,0,1,[gate('M',0)]*64,[1<<63],'64_measurement_records')
# Exact 64 measurements, zero-noise canonicalization, high masks and 12 combined bits.
g=[gate('R',0)]+[gate('M',0) for _ in range(63)];check(1,11,1,g,[1<<i for i in range(11)]+[1<<62],'high_bit_63_records')
# Malformed/nondeterministic controls, overflow and insufficient cap preserve outputs.
bad=[b'',b'qeccircuit',b'qeccircuit 0 1 0 1 M 0 1 0 1',b'qeccircuit 9 1 0 1 M 0 1 0 1',b'qeccircuit 1 1 12 1 M 0 1 0 1',b'qeccircuit 1 1 0 0 M 0 1 0',b'qeccircuit 1 1 0 1 X 0 1 0 1',b'qeccircuit 2 2 0 1 CX 0 0 20 1 M 0 1 0 1',b'qeccircuit 2 2 0 1 CX 0 1 10 1 M 0 1 0 1',b'qeccircuit 1 2 0 1 H 0 2 1 M 0 1 0 1',b'qeccircuit 1 1 0 1 M 1 1 0 1',b'qeccircuit 1 1 0 1 M 0 1 0 2',b'qeccircuit 1 1 0 1 M 0 1 0 0',b'qeccircuit 1 1 0 1 M 0 1 0 1 junk',b'qeccircuit 1 1 0 1 M 0 1 -1 1',b'qeccircuit 1 2 0 1 H 0 1 0 M 0 1 0 1',b'qeccircuit 2 4 0 1 H 0 1 0 CX 0 1 1 0 M 0 1 0 M 1 1 0 1',source(1,0,1,[gate('I',0,den=2**64-1,w=1)]*3+[gate('M',0)],[1]),b'qeccircuit 1 1 0 1 M 0 1 0 1'+b' '*4096]
refusals=[]
for s in bad:
 C.memset(C.byref(r),0xa5,C.sizeof(r));C.memset(dec,0xa5,len(dec));code=lib.nx_qeccircuit_eval(s,len(s),work,C.sizeof(work),C.byref(r),dec,len(dec));assert code!=0 and bytes(r)==b'\xa5'*C.sizeof(r) and bytes(dec)==b'\xa5'*len(dec);refusals.append({'code':code,'source_sha256':hashlib.sha256(s).hexdigest()})
s=source(1,1,1,[gate('M',0)],[1,1]);
for label,wp,wb,dc,rec in [('workspace-size',work,C.sizeof(work)-8,2048,C.byref(r)),('dec-cap',work,C.sizeof(work),1,C.byref(r)),('alias',work,C.sizeof(work),2048,C.cast(work,C.POINTER(R))),('null',None,C.sizeof(work),2048,C.byref(r))]:
 C.memset(C.byref(r),0xa5,C.sizeof(r));C.memset(dec,0xa5,len(dec));code=lib.nx_qeccircuit_eval(s,len(s),wp,wb,rec,dec,dc);assert code!=0 and bytes(r)==b'\xa5'*C.sizeof(r) and bytes(dec)==b'\xa5'*len(dec);refusals.append({'code':code,'control':label})
report={'schema':'nexus.r11.qeccircuit.v1','cases':len(rows),'fault_signatures':faults,'mass_entries_per_backend':mass_count,'decision_entries':decision_count,'wide_u128':wide,'hostile_refusals':len(refusals),'rows':rows,'refusals':refusals};args.output.write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('rows','refusals')})
