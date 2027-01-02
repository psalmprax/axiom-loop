import ctypes as C,pathlib,random,json,hashlib,time,statistics,sys
libpath,outpath=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:]);lib=C.CDLL(str(libpath));U=C.c_uint32;V=C.c_uint64;B=C.c_uint8
class W(C.Structure):_fields_=[('lo',V),('hi',V)]
class R(C.Structure):_fields_=[(x,U) for x in ('version','detector_bits','logical_bits','locations','alts','states','syndromes','support','selected_visits','dense_visits','selected_transitions','dense_transitions','grouped_terms')]+[('reserved',U*3),('denominator',W),('failure',W),('mass_hash',V),('decision_hash',V),('source_hash',V)]
assert C.sizeof(R)==120
lib.nx_qecmodel_eval.argtypes=[C.c_char_p,U,C.c_void_p,U,C.POINTER(R),C.POINTER(B),U];lib.nx_qecmodel_eval.restype=C.c_int32
work=(V*(271360//8))();r=R();dec=(B*2048)();FNV=14695981039346656037

def fnv(data):
 h=FNV
 for v in data:h=((h^v)*1099511628211)&((1<<64)-1)
 return h

def val(w):return w.lo+(w.hi<<64)
def oracle(d,l,locs):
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

def source(d,l,locs):return ('qecmodel '+f'{d} {l} {len(locs)}\n'+'\n'.join(' '.join(map(str,[den,len(alts)]+[v for pair in alts for v in pair])) for den,alts in locs)+'\n').encode()
rows=[];mass_count=decision_count=0;large=0;wv=0

def test(d,l,locs,kind):
 global mass_count,decision_count,large,wv
 s=source(d,l,locs);assert len(s)<=4096
 C.memset(C.byref(r),0xa5,C.sizeof(r));C.memset(dec,0xa5,C.sizeof(dec));status=lib.nx_qecmodel_eval(s,len(s),work,C.sizeof(work),C.byref(r),dec,len(dec));assert status==0,(kind,status,s)
 den,fail,o,ds=oracle(d,l,locs);assert val(r.denominator)==den and val(r.failure)==fail and r.support==sum(v!=0 for v in o) and r.mass_hash==fnv(b''.join(v.to_bytes(16,'little') for v in o)) and r.decision_hash==fnv(bytes(ds)) and r.source_hash==fnv(s) and list(dec[:len(ds)])==ds and all(v==0xa5 for v in dec[len(ds):]),kind
 # Read both actual caller-owned joint-distribution scratch arrays,
 # not merely their diagnostic FNV hashes. Layout is pinned by repr(C).
 selected_base=(64*16+256*16)//8;dense_base=selected_base+8192*2
 for base in (selected_base,dense_base):
  actual=[int(work[base+2*i])+(int(work[base+2*i+1])<<64) for i in range(len(o))]
  assert actual==o,(kind,base)
 assert r.states==len(o) and r.syndromes==len(ds) and r.selected_transitions==r.dense_transitions and r.selected_visits<=r.dense_visits
 mass_count+=len(o);decision_count+=len(ds);large+=den>2**64-1;wv+=r.selected_visits<r.dense_visits
 rows.append({'kind':kind,'d':d,'l':l,'locs':len(locs),'alts':sum(len(z) for _,z in locs),'denominator':str(den),'failure':str(fail),'support':r.support,'selected_visits':r.selected_visits,'dense_visits':r.dense_visits,'transitions':r.selected_transitions,'source_sha256':hashlib.sha256(s).hexdigest(),'mass_hash':r.mass_hash,'decision_hash':r.decision_hash})

rng=random.Random(920270105)
for i in range(120):
 l=rng.randrange(1,5);d=rng.randrange(0,13-l);states=1<<(d+l);locs=[]
 for j in range(rng.randrange(1,12)):
  den=rng.randrange(1,31);left=den;alts=[]
  for a in range(rng.randrange(0,7)):
   w=rng.randrange(left+1);left-=w
   mask=rng.randrange(states) if i%2 else rng.randrange(min(states,8));alts.append((mask,w))
  locs.append((den,alts))
 test(d,l,locs,'random_sparse' if i%2==0 else 'random_general')
# Full 12-bit range, 128-bit result, ties, explicit identity, zero-weight, and exact 64 locations.
for l in (1,2,3,4):
 d=12-l;locs=[(257,[(1<<(j%12),1),((1<<(j%12))^1,2),(0,1),(0,0)]) for j in range(14)];test(d,l,locs,'wide_u128')
test(0,1,[(10,[(0,1),(1,2),(1,3)])],'tie_duplicate_identity')
test(11,1,[(2,[(1<<(j%12),1)]) for j in range(12)],'full_support')
test(0,1,[(2,[(1,1)])]*64,'64_locations_u128')
test(11,1,[(1,[])]*64,'identity64')
test(8,2,[(10,[(1,1),(257,2),(0,1)]),(7,[(2,2),(514,1)]),(13,[(3,4),(259,2),(3,1)]),(11,[(256,1),(512,2)])],'guest_fixture')
# Strict malformed/overflow/shape/alias; out and decisions byte-for-byte unchanged.
bads=[b'',b'qecmodel',b'qecmodel -1 1 1 1 0',b'qecmodel 12 1 1 1 0',b'qecmodel 0 0 1 1 0',b'qecmodel 0 5 1 1 0',b'qecmodel 0 1 0',b'qecmodel 0 1 65',b'qecmodel 0 1 1 0 0',b'qecmodel 0 1 1 10 65',b'qecmodel 0 1 1 10 1 2 1',b'qecmodel 0 1 1 10 1 1 11',b'qecmodel 0 1 1 10 2 1 6 1 5',b'qecmodel 0 1 1 10 1 1',b'qecmodel 0 1 1 10 0 junk',b'qecmodel 0 1 1 18446744073709551616 0',b'qecmodel 0 1 3 18446744073709551615 0 18446744073709551615 0 18446744073709551615 0',b'qecmodel 0 1 1 10 1 1 -1',b'qecmodel 0 1 1 10 1 1 1.0',b'qecmodel 0 1 1 10 0\0',b'qecmodel 0 1 1 10 0'+b' '*4096,source(0,1,[(64,[(1,1)]*64)]*5)]
refusals=[]
for s in bads:
 C.memset(C.byref(r),0xa5,C.sizeof(r));C.memset(dec,0xa5,C.sizeof(dec));status=lib.nx_qecmodel_eval(s,len(s),work,C.sizeof(work),C.byref(r),dec,len(dec));assert status!=0 and bytes(r)==b'\xa5'*C.sizeof(r) and bytes(dec)==b'\xa5'*len(dec);refusals.append({'code':status,'source_sha256':hashlib.sha256(s).hexdigest()})
s=source(8,2,[(10,[(1,1)])]);
for control,wp,wb,dc,rec in [('workspace-size',work,C.sizeof(work)-8,2048,C.byref(r)),('decision-cap',work,C.sizeof(work),255,C.byref(r)),('alias',work,C.sizeof(work),2048,C.cast(work,C.POINTER(R))),('null-work',None,C.sizeof(work),2048,C.byref(r))]:
 C.memset(C.byref(r),0xa5,C.sizeof(r));C.memset(dec,0xa5,C.sizeof(dec));status=lib.nx_qecmodel_eval(s,len(s),wp,wb,rec,dec,dc);assert status!=0 and bytes(r)==b'\xa5'*C.sizeof(r) and bytes(dec)==b'\xa5'*len(dec),control;refusals.append({'code':status,'control':control})
report={'schema':'nexus.r10.qecmodel.v1','cases':len(rows),'mass_entries':mass_count,'decision_entries':decision_count,'wide_u128':large,'selected_visits_reduced':wv,'hostile_refusals':len(refusals),'rows':rows,'refusals':refusals};outpath.write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('rows','refusals')})
