"""Protected CSS parity-phase injection using a transversal 15-wire resource.
Exact one-location Pauli branch census for postselected logical teleportation.
All circuitry local, no hardware claim. Frozen 64/12 data code retained.
"""
from pathlib import Path
from collections import Counter, defaultdict
from functools import lru_cache, reduce
from itertools import combinations
import hashlib,json,math,operator,random,sys,time
HERE=Path(__file__).parent
F=HERE/'frozen'
sys.path.insert(0,str(F))
from local_twofault import build, idles
def bits(m):
 while m:
  b=m&-m;yield b.bit_length()-1;m^=b
def xorrows(m,rows):return reduce(operator.xor,(rows[j] for j in bits(m)),0)
def parity(a,b):return (a&b).bit_count()&1
def syndrome(v,rows):return sum(parity(v,m)<<i for i,m in enumerate(rows))
def rref(rows):
 a=list(rows);r=0;piv=[]
 for q in range(max(a,default=0).bit_length()):
  i=next((i for i in range(r,len(a)) if a[i]>>q&1),None)
  if i is None:continue
  a[i],a[r]=a[r],a[i]
  for j in range(len(a)):
   if j!=r and a[j]>>q&1:a[j]^=a[r]
  r+=1;piv.append(q)
 return a[:r],piv
def null(rows,n):
 a,p=rref(rows);ps=set(p)
 return [(1<<q)|sum((parity(m,1<<q))<<j for m,j in zip(a,p)) for q in range(n) if q not in ps]
def code():
 sx=[sum((bool(i&(1<<j)))<<(i-1) for i in range(1,16)) for j in range(4)]
 lx=(1<<15)-1
 sz=null(sx+[lx],15);lz=7
 assert len(sz)==10 and not syndrome(lz,sx) and parity(lz,lx)==1
 assert all(not syndrome(m,sx+[lx]) for m in sz)
 # X errors: Z syndrome injective for all nonidentity single-site errors;
 # Z errors: X syndrome = nonzero column coordinate.
 assert len({syndrome(1<<q,sz) for q in range(15)})==15
 assert all(syndrome(1<<q,sz) for q in range(15))
 assert len({syndrome(1<<q,sx) for q in range(15)})==15
 return sx,sz,lx,lz
def encoder(rows):
 a,p=rref(rows);n=15;layers=[[('P0',q) for q in range(n)],[('H',q) for q in p]]
 for m,j in zip(a,p):
  for t in bits(m^(1<<j)):layers.append([('CX',j,t)])
 # H controls yield uniform span; CNOTs preserve private pivot variables.
 assert len(a)==5
 assert {xorrows(t,a) for t in range(32)}=={xorrows(t,rows) for t in range(32)}
 return layers
def comm(x,z,axis,m):return parity(z if axis=='X' else x,m)
def global_pauli(local,sites):
 return sum(1<<sites[q] for q in bits(local))
def kind_weight(kind):return 1 if kind=='two' else 15 if kind=='readout' else 5
def forward_local(L,w,flags,loc,p):
 """Independent literal propagation including cat parity output."""
 n=max(q for layer in L for op,*v in layer for q in(v[:1] if op in ('MX','MZ') else v))+1
 l,kind,*qs=loc;x=z=f=0
 if kind=='two':
  i,j=divmod(p,4);a,b=qs;x=((i&1)<<a)|((j&1)<<b);z=((i>>1)<<a)|((j>>1)<<b)
 elif kind=='readout':
  q=qs[0];op,_,b=next(g for g in L[l] if g[0] in ('MX','MZ') and g[1]==q);f^=1<<b
 else:q=qs[0];x=(p&1)<<q;z=(p>>1)<<q
 for layer in L[l+1:]:
  for op,*v in layer:
   a=v[0]
   if op=='CX':
    b=v[1]
    if x>>a&1:x^=1<<b
    if z>>b&1:z^=1<<a
   elif op=='CZ':
    b=v[1]
    if x>>a&1:z^=1<<b
    if x>>b&1:z^=1<<a
   elif op=='H':
    if (x>>a^z>>a)&1:x^=1<<a;z^=1<<a
   elif op=='P0':x&=~(1<<a);z&=~(1<<a)
   elif op in ('MX','MZ'):
    if ((z if op=='MX' else x)>>a)&1:f^=1<<v[1]
    x&=~(1<<a);z&=~(1<<a)
 mask=(1<<w)-1;return (x&mask)|((z&mask)<<w)|(f<<(2*w))

@lru_cache(None)
def compact_flags(w):
 from select_flags import prep_danger
 D=prep_danger(w)
 if not D:return ()
 full=(1<<len(D))-1
 rng=random.Random(27741+w);candidates={(1<<i)|(1<<j) for i in range(w) for j in range(i+1,w)}
 for weight in (4,6,8):
  if weight<=w:
   for _ in range(600):candidates.add(sum(1<<q for q in rng.sample(range(w),weight)))
 opts=[]
 for m in candidates:
  v=sum(parity(m,x)<<j for j,x in enumerate(D))
  if v:opts.append((m,v,m.bit_count()+2))
 left=full;chosen=[]
 while left:
  m,v,c=min(opts,key=lambda z:(-(left&z[1]).bit_count()/z[2],z[2],z[0]));assert left&v
  chosen.append((m,v,c));left&=~v
 for i in range(len(chosen)-1,-1,-1):
  rest=chosen[:i]+chosen[i+1:]
  if reduce(operator.or_,(z[1] for z in rest),0)==full:chosen=rest
 assert all(any(parity(m,d) for m,v,c in chosen) for d in D)
 return tuple(sorted(m for m,v,c in chosen))

@lru_cache(None)
def local(w,axis,compact=False):
 if compact=='best':
  A=local(w,axis,False);B=local(w,axis,True)
  return min((A,B),key=lambda q:(sum(q[1]['locations'].values())+(79-w)*q[1]['ticks'],q[1]['peak_ancillas']))
 masks=compact_flags(w) if compact else None
 L,n,Fcount=build(w,axis,'full',1,masks);X=[1<<i if i<w else 0 for i in range(n)];Z=[1<<(w+i) if i<w else 0 for i in range(n)];r=[]
 for l in range(len(L)-1,-1,-1):
  for q in idles(L,w,False)[l]:r.append(((l,'idle',q),(X[q],Z[q],X[q]^Z[q])))
  for op,*v in reversed(L[l]):
   a=v[0]
   if op in ('MX','MZ'):
    b=v[1];flag=1<<(2*w+b);r.append(((l,'readout',a),(flag,)))
    if op=='MX':X[a]=0;Z[a]=flag
    else:X[a]=flag;Z[a]=0
   elif op=='P0':
    r.append(((l,'prep',a),(X[a],Z[a],X[a]^Z[a])));X[a]=Z[a]=0
   elif op=='H':
    r.append(((l,'single',a),(X[a],Z[a],X[a]^Z[a])));X[a],Z[a]=Z[a],X[a]
   else:
    b=v[1];A=(0,X[a],Z[a],X[a]^Z[a]);B=(0,X[b],Z[b],X[b]^Z[b])
    r.append(((l,'two',a,b),tuple(A[i]^B[j] for i in range(4) for j in range(4) if i or j)))
    if op=='CX':X[a]^=X[b];Z[b]^=Z[a]
    else:X[a]^=Z[b];X[b]^=Z[a]
 mask=(1<<w)-1;hist=Counter()
 # Full verifier flags are lower Fcount bits. Last bit is parity report.
 rng=random.Random(9217+w+int(axis=='Z')*100);checked=0
 for loc,outs in rng.sample(r,min(96,len(r))):
  p=rng.randrange(1,len(outs)+1);assert forward_local(L,w,Fcount,loc,p)==outs[p-1],(w,axis,loc,p)
  checked+=1
 for loc,outs in r:
  for o in outs:
   x=o&mask;z=(o>>w)&mask;f=o>>(2*w)
   flags=f&((1<<Fcount)-1);s=(f>>Fcount)&1
   assert f>>(Fcount+1)==0
   # Modulo the *measured* operator, including the logical parity
   # projection, accepted faults spread at most one data site.
   if not flags:
    x2=x^(mask if axis=='X' else 0);z2=z^(mask if axis=='Z' else 0)
    if (x2|z2).bit_count()<(x|z).bit_count():x,z=x2,z2
    assert (x|z).bit_count()<=1,(w,axis,x,z,loc)
   hist[(x,z,int(bool(flags)),s,loc[1])]+=1
 resources={'ticks':len(L),'peak_ancillas':n-w,'control_gates':sum(op in ('CX','CZ') for layer in L for op,*v in layer),'locations':Counter(loc[1] for loc,o in r),'branches':sum(len(o) for loc,o in r),'direct_checks':checked}
 return hist,resources
def stage_faults(check,N,compact=False):
 axis,m,tag=check;sites=list(bits(m));H,R=local(len(sites),axis,compact)
 for (x,z,flag,s,kind),count in H.items():
  yield global_pauli(x,sites),global_pauli(z,sites),flag,s,kind,count
 # All nonparticipating data and logical resource wires are alive idle
 # in each layer. They cannot change this check's measurement record.
 for q in set(range(N))-set(sites):
  for p in (1,2,3):yield (1<<q if p&1 else 0),(1<<q if p&2 else 0),0,0,'idle',R['ticks']
def resources(checks,N,compact=False):
 out=Counter();peak=0
 for axis,m,tag in checks:
  w=m.bit_count();H,R=local(w,axis,compact)
  out.update(R['locations']);out['idle']+=(N-w)*R['ticks'];out['ticks']+=R['ticks'];out['control_gates']+=R['control_gates'];peak=max(peak,R['peak_ancillas'])
 out['peak_cat_ancillas']=peak;return dict(out)
def encoding_faults(L,N=79):
 # Global data wires 0..63 never touched; resource wires 64..78.
 X=[1<<i for i in range(15)];Z=X.copy();h=Counter();locs=Counter()
 for l in reversed(L):
  used={q for op,*v in l for q in v}
  for q in set(range(15))-used:
   locs['idle']+=1
   for x,z in ((X[q],0),(0,Z[q]),(X[q],Z[q])):h[(x<<64,z<<64,'idle')]+=1
  for q in range(64):
   locs['idle']+=1
   for x,z in ((1<<q,0),(0,1<<q),(1<<q,1<<q)):h[(x,z,'idle')]+=1
  for op,*v in reversed(l):
   a=v[0]
   if op=='CX':
    b=v[1];locs['two']+=1
    for p in range(1,16):
     i,j=divmod(p,4);x=(X[a] if i&1 else 0)^(X[b] if j&1 else 0);z=(Z[a] if i&2 else 0)^(Z[b] if j&2 else 0)
     # X or Z output can cross under H gates. Our encoder's H gates
     # precede every CNOT; before H reverse update swap type signatures.
     h[(x<<64,z<<64,'two')]+=1
    X[a]^=X[b];Z[b]^=Z[a]
   elif op=='H':
    locs['single']+=1
    for x,z in ((X[a],0),(0,Z[a]),(X[a],Z[a])):h[(x<<64,z<<64,'single')]+=1
    # Prep faults before H swap X/Z response; CNOT fanout can spread X.
    # Handle P0 layer below independently because X/Z arrays don't store type.
   else:
    locs['prep']+=1
    # All H applied after P0. If wire H target, post-prep X -> Z,
    # post-prep Z -> X. Uniform all three branches unchanged as a set.
    for x,z in ((X[a],0),(0,Z[a]),(X[a],Z[a])):h[(x<<64,z<<64,'prep')]+=1
 # Idle on H-free resource wires at H layer occurs after H; no difference.
 return h,locs
def frozen_data():
 d=json.loads((F/'code.json').read_text())['code'];b=json.loads((F/'check-basis.json').read_text())['proof']
 sx=list(map(int,b['X']['new_basis']));sz=list(map(int,b['Z']['new_basis']))
 terms=json.loads((F/'results.json').read_text())['targets']
 return sx,sz,terms
def make_checks(m):
 sx,sz,terms=frozen_data();rx,rz,lx,lz=code()
 data=[('X',a,'S') for a in sx]+[('Z',a,'S') for a in sz]
 rcode=[('X',a<<64,'S') for a in rx]+[('Z',a<<64,'S') for a in rz]
 pre=rcode+[('X',lx<<64,'S')]
 joint=('Z',m|(lz<<64),'J')
 post=rcode+3*(data+rcode+[joint])
 return pre,post
def comm_report(x,z,checks):
 return sum(comm(x,z,a,m)<<i for i,(a,m,t) in enumerate(checks))
def check_census(checks,N,mode,compact=False):
 """Exact single event signatures and observed outcomes; all other operations ideal."""
 J=sum(1<<i for i,(_,_,t) in enumerate(checks) if t=='J');S=((1<<len(checks))-1)^J
 # Precompute complete check signatures; propagate only linear Pauli frame.
 Xcols=[comm_report(1<<q,0,checks) for q in range(N)]
 Zcols=[comm_report(0,1<<q,checks) for q in range(N)]
 def syn(x,z):return reduce(operator.xor,(Xcols[q] for q in bits(x)),0)^reduce(operator.xor,(Zcols[q] for q in bits(z)),0)
 counts=Counter();kind=defaultdict(Counter);witness=[];accepted=[]
 for i,check in enumerate(checks):
  sfx=((1<<len(checks))-1)^((1<<(i+1))-1)
  for x,z,flag,flip,k,n in stage_faults(check,N,compact):
   reports=(syn(x,z)&sfx)|(flip<<i)
   if flag:decision='reject_flag'
   elif reports&S:decision='reject_syndrome'
   elif (reports&J) not in (0,J):decision='reject_joint_disagreement'
   elif J and reports&J:decision='accepted_wrong_joint'
   elif (x|z).bit_count()>1:decision='accepted_spread'
   else:decision='accepted_contained'
   if decision.startswith('accepted') and decision!='accepted_contained':witness.append((i,x,z,flag,flip,k,n,reports))
   counts[decision]+=n;kind[k][decision]+=n
   if mode=='pre' and decision=='accepted_contained':accepted.append((x,z,k,n))
 return {'branches':dict(counts),'by_kind':{k:dict(v) for k,v in kind.items()},'witnesses':witness[:8],'bad':counts['accepted_wrong_joint']+counts['accepted_spread']},accepted
def resource_census(m):
 pre,post=make_checks(m);rx,rz,lx,lz=code();L=encoder(rx+[lx]);h,locations=encoding_faults(L)
 counts=Counter();kinds=defaultdict(Counter)
 for (x,z,k),n in h.items():
  # If clean pre-verification accepts, resource Pauli commutes with
  # all 15 independent state stabilizers and is therefore harmless.
  if comm_report(x,z,pre):d='reject_pre_syndrome'
  elif ((x|z)&((1<<64)-1)):d='reject_post_data'
  else:d='accepted_exact'
  counts[d]+=n;kinds[k][d]+=n
 pre_r,accepted=check_census(pre,79,'pre')
 assert not pre_r['bad']
 for x,z,k,n in accepted:
  # Any nonidentity weight-one resource Pauli through transversal
  # P8 is a traceless local operator in span X,Y,Z (or Z). Every
  # constituent anticommutes with at least one post-stabilizer.
  if x|z:
   q=next(bits(x|z))
   assert all(comm_report(t[0],t[1],post) for t in ((1<<q,0),(0,1<<q),(1<<q,1<<q)))
   d='reject_post_syndrome'
  else:d='accepted_exact'
  counts[d]+=n;kinds[k][d]+=n
 for k,vals in pre_r['by_kind'].items():
  for d,n in vals.items():
   if d.startswith('reject'):counts[d]+=n;kinds[k][d]+=n
 # 15 transversal phases and 64 data idle locations, all three nonidentity
 # one-site Pauli branches. Each is detected by clean later checks.
 for q in range(79):
  for x,z in ((1<<q,0),(0,1<<q),(1<<q,1<<q)):assert comm_report(x,z,post)
  k='single' if q>=64 else 'idle';counts['reject_post_syndrome']+=3;kinds[k]['reject_post_syndrome']+=3
 a=resources(pre,79);b=resources(post,79)
 full=Counter(locations)
 for r in (a,b):
  for k in ('idle','two','single','prep','readout'):full[k]+=r.get(k,0)
 full['single']+=15;full['idle']+=64
 assert sum(counts.values())==sum((15 if k=='two' else 1 if k=='readout' else 3)*v for k,v in full.items())-sum(post_r for post_r in (0,))-sum((15 if k=='two' else 1 if k=='readout' else 3)*b.get(k,0) for k in ('idle','two','single','prep','readout'))
 return counts,kinds,full,pre,post,L,a,b
def phase_rule(a,m,n):
 # After joint measurement ZD ZA parity m, X readout n and its
 # transversal data Z correction, the induced phase is (-1)^m*a.
 # In the even case m=1, 2a mod8 is always Pauli Z^bit.
 return ((-1 if m else 1)*a+4*(n^(n^(int(bool(m))*(a//2%2) if a%2==0 else 0))))%8
def verify_rules():
 import cmath
 zeta=cmath.exp(1j*math.pi/4);rx,rz,lx,lz=code();checked=0
 # Verify all 32 codewords of |+_L>; physical T^-a parity gives
 # logical +a and no phase on X stabilizer orbit.
 for a in range(1,8):
  for t in (0,1):
   for j in range(16):
    word=xorrows(j,rx)^(lx if t else 0)
    assert (-a*word.bit_count())%8==(a*t)%8;checked+=1
 # Exact branch exponent: amplitude for logical b and anc k=b xor m.
 # X readout sign (-1)^(n*k); after Z^n (and even-m correction)
 # relative exponent equals a, or -a in odd m=1 branch.
 branch_checks=0
 for a in range(1,8):
  for m in (0,1):
   for n in (0,1):
    e=[a*(b^m)+4*n*(b^m)+4*n*b for b in (0,1)]
    e1=(e[1]-e[0])%8
    assert e1==((-1 if m else 1)*a)%8
    if a%2==0:
     assert (e1+4*m*(a//2%2))%8==a;branch_checks+=1
    elif m==0:assert e1==a;branch_checks+=1
    else:
     for m2 in (0,1):
      for n2 in (0,1):
       e2=[2*a*(b^m2)+4*n2*(b^m2)+4*n2*b for b in (0,1)]
       assert (e1+e2[1]-e2[0]+4*m2)%8==a
       branch_checks+=1
 # X readout code: Hamming syndrome from four X stabilizer checks.
 # All 2048 legal X strings, all 15 bit flips plus no flip; restore exactly.
 col={syndrome(1<<q,rx):1<<q for q in range(15)};col[0]=0
 reads=0
 for v in range(1<<15):
  if syndrome(v,rx):continue
  for q in range(16):
   err=(1<<q) if q<15 else 0;obs=v^err
   recovered=obs^col[syndrome(obs,rx)];assert recovered==v
   reads+=1
 return {'transversal_codeword_checks':checked,'injection_branch_checks':branch_checks,'destructive_readout_checks':reads}
def main():
 t=time.monotonic();sx,sz,terms=frozen_data();rx,rz,lx,lz=code();report={'scope':__doc__,'ideal_checks':verify_rules(),'arms':[],'rm_code':{'sx':rx,'sz':rz,'logical_x':lx,'logical_z':lz},'locally_certified_gadgets':[]}
 # Test one parity representative of every actual min support weight and
 # all 78 ideal logical operators independently.
 for term in terms:
  assert syndrome(term['mask'],sx)==0
  # The actual original frozen logical-X basis checks the logical label.
  d=json.loads((F/'code.json').read_text())['code'];assert syndrome(term['mask'],list(map(int,d['lx'])))==term['logical_mask']
 for w in sorted(set(int(r['mask']).bit_count() for r in terms)):
  term=next(r for r in terms if r['mask'].bit_count()==w);m=term['mask']
  counts,kinds,full,pre,post,L,a,b=resource_census(m)
  post_r,_=check_census(post,79,'post')
  assert post_r['bad']==0,post_r
  for k,vals in post_r['by_kind'].items():
   for d,n in vals.items():counts[d]+=n;kinds[k][d]+=n
  # Destructive RM X measurement and the reserved 64-wire data recovery
  # tick. Each readout bit flip corrected by exact Hamming lookup;
  # one data idle or active Pauli recovery-gate fault remains one-site.
  full['readout']+=15;counts['accepted_contained']+=15;kinds['readout']['accepted_contained']+=15
  full['idle']+=64;counts['accepted_contained']+=3*64;kinds['idle']['accepted_contained']+=3*64
  # Resource count uses all data recovery sites, active gates plus idle;
  # worst-case W parallel physical Z gates; no logical feedback oracle.
  full['single']+=w;full['idle']+=64-w
  counts['accepted_contained']+=3*64;kinds['single']['accepted_contained']+=3*w;kinds['idle']['accepted_contained']+=3*(64-w)
  n=sum(full.values());branches=sum((15 if k=='two' else 1 if k=='readout' else 3)*v for k,v in full.items())
  assert sum(counts.values())==branches,(counts,full,branches)
  assert all(v>=0 for v in counts.values())
  bad=sum(v for d,v in counts.items() if d.startswith('accepted') and d not in ('accepted_contained','accepted_exact'))
  assert bad==0
  reject=sum(kind_weight(k)*v for k,vals in kinds.items() for d,v in vals.items() if d.startswith('reject'))/15
  row={'support_weight':w,'actual_logical_mask':term['logical_mask'],'actual_physical_mask':m,'locations':dict(full),'all_locations':n,'all_single_branches':branches,'outcomes':dict(counts),'by_kind':{k:dict(v) for k,v in kinds.items()},'one_event_reject_coefficient':reject,'accepted_uncontained':bad,'ticks':len(L)+a['ticks']+1+b['ticks']+2,'peak_total_wires':79+max(a['peak_cat_ancillas'],b['peak_cat_ancillas']),'control_gates':sum(len(l) for l in L if l and l[0][0]=='CX')+a['control_gates']+b['control_gates'],'post_gadget_resources':b,'pre_gadget_resources':a,'max_two_injections_locations':2*n}
  row['conditional_two_plus_bounds']={}
  for p in (1e-10,1e-9,1e-8,1e-7):
   # Max two rounds for odd-phase deterministic correction. All single
   # faults either abort or preserve logical action modulo residual weight1.
   N=2*n;tail=math.comb(N,2)*p*p;clean=(1-p)**N
   row['conditional_two_plus_bounds'][str(p)]={'accepted_wrong_unconditional_upper':min(1,tail),'accepted_wrong_given_acceptance_upper':min(1,tail/clean),'acceptance_lower':clean}
  report['arms'].append(row);print(w,n,branches,counts,'ticks',row['ticks'],'CX/CZ',row['control_gates'],flush=True)
 for w,axis in sorted({(m.bit_count(),a) for row in report['arms'] for a,m,t in sum((list(v) for v in make_checks(row['actual_physical_mask'])),[])}):
  _,R=local(w,axis);report['locally_certified_gadgets'].append({'w':w,'axis':axis,**R})
 report['elapsed_s']=time.monotonic()-t
 (HERE/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
