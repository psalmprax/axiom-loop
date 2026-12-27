"""Independent actual physical forward replay of streamed phase checks;
deferred-data syndrome persistence checked by observed final detector."""
from streamed import *
def layers(check,N):
 a,m,t=check;w=m.bit_count();A=local(w,a,False);B=local(w,a,True);C=chosen_local(w,a,N)
 return build(w,a,'full',1,compact_flags(w) if C is B else None)
def locations(check,N):
 a,m,t=check;ss=list(bits(m));L,n,f=layers(check,N);w=len(ss)
 for i,l in enumerate(L):
  for q in idles(L,w,False)[i]:yield (i,'idle',q)
  for q in set(range(N))-set(ss):yield (i,'external_idle',q)
  for op,*v in l:yield (i,'readout' if op in ('MX','MZ') else 'two' if op in ('CX','CZ') else 'prep' if op=='P0' else 'single',*(v[:1] if op in ('MX','MZ') else v))
def forward(check,N,x,z,loc=None,p=0):
 a,m,t=check;ss=list(bits(m));L,n,f=layers(check,N);w=len(ss);mapping=ss+list(range(N,N+n-w));obs=0
 def inject(qs,p):
  nonlocal x,z
  if len(qs)==2:
   a,b=qs;i,j=divmod(p,4);x^=((i&1)<<a)|((j&1)<<b);z^=((i>>1)<<a)|((j>>1)<<b)
  else:q=qs[0];x^=(p&1)<<q;z^=(p>>1)<<q
 for i,l in enumerate(L):
  if i==len(L)-2 and obs&((1<<f)-1):return x&((1<<N)-1),z&((1<<N)-1),True,0
  for op,*v in l:
   q=mapping[v[0]]
   if op=='P0':x&=~(1<<q);z&=~(1<<q);k='prep'
   elif op=='H':
    if (x>>q^z>>q)&1:x^=1<<q;z^=1<<q
    k='single'
   elif op=='CX':
    b=mapping[v[1]]
    if x>>q&1:x^=1<<b
    if z>>b&1:z^=1<<q
    k='two'
   elif op=='CZ':
    b=mapping[v[1]]
    if x>>q&1:z^=1<<b
    if x>>b&1:z^=1<<q
    k='two'
   else:
    k='readout';obs^=(((z if op=='MX' else x)>>q)&1)<<v[1]
    if loc==(i,k,v[0]):obs^=1<<v[1]
    x&=~(1<<q);z&=~(1<<q)
   if k!='readout' and loc==(i,k,*v):inject([mapping[q] for q in v],p)
  if loc and loc[0]==i and loc[1] in ('idle','external_idle'):inject([mapping[loc[2]] if loc[1]=='idle' else loc[2]],p)
 assert not (x|z)>>N
 return x,z,bool(obs&((1<<f)-1)),(obs>>f)&1
def run():
 _,_,terms=frozen_data();dc,ac=axis_cover();rx,rz,lx,lz=code();rng=random.Random(74159);stats=Counter();seen=Counter()
 # Three support weights and first/middle/last positions of k4 resource
 # group. Passive blocks use actual idle locations, not logical fault oracle.
 for w in (7,8,9):
  t=next(t for t in terms if t['weight']==w);m=t['mask']
  for passive in (0,1,3):
   N=79+15*passive;J=('Z',m|(lz<<64),'J');checks=[J,J]+[('Z',v<<64,'S') for v in ac]
   pools=defaultdict(list)
   for i,C in enumerate(checks):
    for l in locations(C,N):pools[l[1]].append((i,l))
   plan=[rng.choice(pool) for pool in pools.values() for _ in range(5)]
   for fk,loc in plan:
    p=rng.randrange(1,16 if loc[1]=='two' else 2 if loc[1]=='readout' else 4);m0=rng.randrange(2);x=z=0;reports=[];reject=None
    for i,C in enumerate(checks):
     x,z,flag,s=forward(C,N,x,z,loc if i==fk else None,p)
     if flag:reject='flag';break
     if i==fk:
      m1=C[1];x2,z2=x,z^m1
      if (x2|z2).bit_count()<(x|z).bit_count():x,z=x2,z2
     if C[2]=='S' and s:reject='resource_syndrome';break
     if C[2]=='J':reports.append(m0^s)
     if len(reports)==2 and len(set(reports))>1:reject='joint_disagreement';break
    if reject is not None:stats['reject_'+reject]+=1
    else:
     # Data X syndrome persists through later ideal diagonal gates;
     # actually run the final clean data-Z detector on its Pauli frame.
     xx=x&((1<<64)-1);zz=z&((1<<64)-1);reject_data=False
     for m1 in dc:
      xx,zz,f,s=forward(('Z',m1,'S'),64,xx,zz)
      if f or s:reject_data=True;break
     if reject_data:stats['reject_final_data_X']+=1
     elif x>>79:stats['reject_passive_resource_X']+=1
     else:
      assert reports==[m0,m0] and (x|z).bit_count()<=1
      stats['accepted_contained_or_exact']+=1
    seen[loc[1]]+=1
 out={'cases':sum(stats.values()),'actual_stream_outcomes':dict(stats),'physical_fault_kinds':dict(seen)}
 (HERE/'independent-stream-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
if __name__=='__main__':run()
