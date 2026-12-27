"""Independent forward Pauli propagation through physical selected cat gates,
plus encoded resource amplitude and destructive readout checks."""
from compact_injection import *
def layers_for(w,axis):
 A=local(w,axis,False);B=local(w,axis,True)
 C=min((A,B),key=lambda q:(sum(q[1]['locations'].values())+(79-w)*q[1]['ticks'],q[1]['peak_ancillas']))
 return build(w,axis,'full',1,compact_flags(w) if C is B else None)
def locations_for(check):
 axis,m,tag=check;ss=list(bits(m));w=len(ss);L,n,F=layers_for(w,axis)
 # represent local gates by local site index; outside-check data idle by
 # a separate external wire tag. Same physical time slots, no fake fault.
 for i,l in enumerate(L):
  for q in idles(L,w,False)[i]:yield (i,'idle',q)
  for q in set(range(79))-set(ss):yield (i,'external_idle',q)
  for op,*v in l:
   yield (i,'readout' if op in ('MX','MZ') else 'two' if op in ('CX','CZ') else 'prep' if op=='P0' else 'single',*(v[:1] if op in ('MX','MZ') else v))
def simulate_check(x,z,check,loc=None,p=0):
 axis,m,tag=check;ss=list(bits(m));w=len(ss);L,n,Fcount=layers_for(w,axis);mapping=ss+list(range(79,79+n-w));obs=0
 def inject(qs,p):
  nonlocal x,z
  if len(qs)==2:
   a,b=qs;i,j=divmod(p,4);x^=((i&1)<<a)|((j&1)<<b);z^=((i>>1)<<a)|((j>>1)<<b)
  else:q=qs[0];x^=(p&1)<<q;z^=(p>>1)<<q
 for i,l in enumerate(L):
  if i==len(L)-2 and obs&((1<<Fcount)-1):
   return x&((1<<79)-1),z&((1<<79)-1),True,0
  for op,*v in l:
   a=mapping[v[0]]
   if op=='P0':x&=~(1<<a);z&=~(1<<a);k='prep'
   elif op=='H':
    if (x>>a^z>>a)&1:x^=1<<a;z^=1<<a
    k='single'
   elif op=='CX':
    b=mapping[v[1]]
    if x>>a&1:x^=1<<b
    if z>>b&1:z^=1<<a
    k='two'
   elif op=='CZ':
    b=mapping[v[1]]
    if x>>a&1:z^=1<<b
    if x>>b&1:z^=1<<a
    k='two'
   else:
    k='readout';obs^=(((z if op=='MX' else x)>>a)&1)<<v[1]
    if loc==(i,k,v[0]):obs^=1<<v[1]
    x&=~(1<<a);z&=~(1<<a)
   if k!='readout' and loc==(i,k,*v):inject([mapping[q] for q in v],p)
  if loc and loc[0]==i and loc[1] in ('idle','external_idle'):
   inject([mapping[loc[2]] if loc[1]=='idle' else loc[2]],p)
 assert not (x|z)>>79
 return x,z,bool(obs&((1<<Fcount)-1)),(obs>>Fcount)&1
def replay():
 r=json.loads((HERE/'compact-receipt.json').read_text());rng=random.Random(277431);stats=Counter();seen=Counter()
 # Full actual physical gate-stream replay on every distinct support
 # weight. Random fault location chosen before execution; observed
 # measurement errors are outputs of the independent simulator.
 for row in r['arms']:
  checks=[tuple(v) for v in row['post_checks']]
  pools=defaultdict(list)
  for i,C in enumerate(checks):
   for loc in locations_for(C):pools[loc[1]].append((i,loc))
  plan=[rng.choice(pool) for pool in pools.values() for _ in range(8)]
  plan.extend((k,rng.choice(list(locations_for(checks[k])))) for k in (rng.randrange(len(checks)) for _ in range(120)))
  for k,loc in plan:
   p=rng.randrange(1,16 if loc[1]=='two' else 2 if loc[1]=='readout' else 4);m0=rng.randrange(2)
   x=z=0;reports=[];done=False
   for i,check in enumerate(checks):
    x,z,flag,flip=simulate_check(x,z,check,loc if i==k else None,p)
    if flag:stats['reject_flag']+=1;done=True;break
    if i==k:
     # Verifier-only gauge reduction by the measured projector M.
     # Actual observed record, not gauge, drives rejection/acceptance.
     a,m,t=check;x2=x^(m if a=='X' else 0);z2=z^(m if a=='Z' else 0)
     if (x2|z2).bit_count()<(x|z).bit_count():x,z=x2,z2
    if check[2]=='S' and flip:stats['reject_syndrome']+=1;done=True;break
    if check[2]=='J':reports.append(m0^flip)
    if len(reports)==2 and len(set(reports))>1:stats['reject_joint_disagreement']+=1;done=True;break
   if not done:
    assert reports==[m0,m0] and (x|z).bit_count()<=1,(row['support_weight'],k,loc,p,reports,x,z)
    stats['accepted_contained']+=1
   seen[loc[1]]+=1
 # Independent direct encoded amplitudes: sparse actual RM codewords,
 # simulate parity projector and full X-basis measurement on random
 # legal classical readout strings. Use 32 physical amplitudes/resource.
 rx,rz,lx,lz=code();import cmath
 zeta=cmath.exp(1j*math.pi/4);verified=0;maxerr=0.
 valid=[v for v in range(1<<15) if not syndrome(v,rx)]
 # At a given parity eigenvalue b of arbitrary data state and true
 # joint outcome m, select resource logical k=b xor m physically.
 for a in range(1,8):
  for m in (0,1):
   for read in rng.sample(valid,48):
    n=parity(read,lx);amps=[]
    for b in (0,1):
     vals=[]
     for j in range(16):
      w=xorrows(j,rx)^(lx if b^m else 0)
      vals.append(zeta**((-a*w.bit_count())%8)*(-1 if parity(read,w) else 1))
     amps.append(sum(vals)/16)
    expected=zeta**(((-1 if m else 1)*a)%8)*(-1 if n else 1)
    err=abs(amps[1]/amps[0]-expected);maxerr=max(maxerr,err);assert err<1e-12
    verified+=1
 out={'physical_post_stream_replays':dict(stats),'physical_fault_kinds':dict(seen),'physical_encoded_resource_amplitude_probes':verified,'max_complex_error':maxerr}
 (HERE/'independent-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
if __name__=='__main__':replay()
