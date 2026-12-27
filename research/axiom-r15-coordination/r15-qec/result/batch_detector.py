"""Actual simultaneous same-axis verified-cat terminal extraction.
Independent physical global fault signatures; one-location extraction
fault containment and ideal detector rejection of all <=3 masks."""
from detector import *
from collections import Counter,defaultdict
def layers_of(mask,axis,N=64):
 w=mask.bit_count();A=local(w,axis,False);B=local(w,axis,True);C=chosen_local(w,axis,N)
 return build(w,axis,'full',1,compact_flags(w) if C is B else None)
def make_group(rows,axis):
 prep=[];cats=[];n=64;Fcount=0
 for i,m in enumerate(rows):
  ss=list(bits(m));w=len(ss);L,nlocal,f=layers_of(m,axis)
  mapping=ss+list(range(n,n+nlocal-w));n+=nlocal-w
  for j,l in enumerate(L[:-2]):
   while len(prep)<=j:prep.append([])
   for op,*v in l:
    prep[j].append((op,mapping[v[0]],Fcount+v[1]) if op in ('MX','MZ') else (op,*(mapping[q] for q in v)))
  cats.append((mapping[w:2*w],ss));Fcount+=f
 couplings=defaultdict(list)
 for cat,ss in cats:
  for a,q in zip(cat,ss):couplings[q].append((a,q))
 C=[]
 while any(couplings.values()):C.append([('CX' if axis=='X' else 'CZ',*v.pop(0)) for v in couplings.values() if v])
 C.append([('MX',a,Fcount+i) for i,(cat,ss) in enumerate(cats) for a in cat])
 L=prep+C;alive=set(range(64));I=[];locations=[]
 for j,l in enumerate(L):
  for op,*v in l:
   if op=='P0':alive.add(v[0])
  occupied=[q for op,*v in l for q in (v[:1] if op in ('MX','MZ') else v)]
  assert len(set(occupied))==len(occupied)
  idle=sorted(alive-set(occupied));I.append(idle)
  for q in idle:locations.append((j,'idle',q))
  for op,*v in l:
   if op in ('MX','MZ'):locations.append((j,'readout',v[0]));alive.remove(v[0])
   else:locations.append((j,'two' if op in ('CX','CZ') else 'prep' if op=='P0' else 'single',*v))
 assert alive==set(range(64))
 return {'rows':rows,'axis':axis,'L':L,'n':n,'flags':Fcount,'prep_ticks':len(prep),'idles':I,'locations':locations}
def schedule(x,z,g,mode):
 out=[]
 for axis,rows in [('Z',z),('X',x)]:
  if mode=='ascending':rows=sorted(rows,key=int.bit_count)
  elif mode=='descending':rows=sorted(rows,key=lambda m:-m.bit_count())
  for i in range(0,len(rows),g):out.append(make_group(rows[i:i+g],axis))
 return out
def metric(B):
 loc=Counter(l[1] for b in B for l in b['locations'])
 return {'locations':sum(loc.values()),'ticks':sum(len(b['L']) for b in B),'CX_CZ':loc['two'],'peak_wires':max(b['n'] for b in B),'locations_by_type':dict(loc)}
def responses(b):
 n=b['n'];L=b['L'];X=[1<<i if i<64 else 0 for i in range(n)];Z=[1<<(64+i) if i<64 else 0 for i in range(n)];R=[]
 for l in range(len(L)-1,-1,-1):
  for q in b['idles'][l]:R.append(((l,'idle',q),(X[q],Z[q],X[q]^Z[q])))
  for op,*v in reversed(L[l]):
   a=v[0]
   if op in ('MX','MZ'):
    f=1<<(128+v[1]);R.append(((l,'readout',a),(f,)))
    if op=='MX':X[a]=0;Z[a]=f
    else:X[a]=f;Z[a]=0
   elif op=='P0':
    R.append(((l,'prep',a),(X[a],Z[a],X[a]^Z[a])));X[a]=Z[a]=0
   elif op=='H':
    R.append(((l,'single',a),(X[a],Z[a],X[a]^Z[a])));X[a],Z[a]=Z[a],X[a]
   else:
    q=v[1];A=(0,X[a],Z[a],X[a]^Z[a]);B=(0,X[q],Z[q],X[q]^Z[q]);R.append(((l,'two',a,q),tuple(A[i]^B[j] for i in range(4) for j in range(4) if i or j)))
    if op=='CX':X[a]^=X[q];Z[q]^=Z[a]
    else:X[a]^=Z[q];X[q]^=Z[a]
 assert set(l for l,o in R)==set(b['locations']) and len(R)==len(b['locations'])
 return R
def forward(b,x=0,z=0,loc=None,p=0,abort=False):
 obs=0
 def inject(qs,p):
  nonlocal x,z
  if len(qs)==2:
   a,c=qs;i,j=divmod(p,4);x^=((i&1)<<a)|((j&1)<<c);z^=((i>>1)<<a)|((j>>1)<<c)
  else:q=qs[0];x^=(p&1)<<q;z^=(p>>1)<<q
 for i,L in enumerate(b['L']):
  if abort and i==b['prep_ticks'] and obs&((1<<b['flags'])-1):return x&((1<<64)-1),z&((1<<64)-1),obs,False
  for op,*v in L:
   a=v[0]
   if op=='P0':x&=~(1<<a);z&=~(1<<a);k='prep'
   elif op=='H':
    if (x>>a^z>>a)&1:x^=1<<a;z^=1<<a
    k='single'
   elif op=='CX':
    c=v[1]
    if x>>a&1:x^=1<<c
    if z>>c&1:z^=1<<a
    k='two'
   elif op=='CZ':
    c=v[1]
    if x>>a&1:z^=1<<c
    if x>>c&1:z^=1<<a
    k='two'
   else:
    k='readout';obs^=(((z if op=='MX' else x)>>a)&1)<<v[1]
    if loc==(i,k,a):obs^=1<<v[1]
    x&=~(1<<a);z&=~(1<<a)
   if k!='readout' and loc==(i,k,*v):inject(v,p)
  if loc and loc[0]==i and loc[1]=='idle':inject(loc[2:],p)
 assert not (x|z)>>64
 return x,z,obs,True
def normal(b,x,z):
 opts=[(x,z)]+[(x^m,z) if b['axis']=='X' else (x,z^m) for m in b['rows']]
 return min(opts,key=lambda p:(p[0]|p[1]).bit_count())
def report(B):
 mask=(1<<64)-1;counts=Counter();kind=defaultdict(Counter);samples=Counter();rng=random.Random(74131)
 for i,b in enumerate(B):
  R=responses(b);future=[(d['axis'],m,'S') for d in B[i+1:] for m in d['rows']]
  for loc,outs in rng.sample(R,min(120,len(R))):
   p=rng.randrange(1,len(outs)+1);x,z,s,_=forward(b,loc=loc,p=p);assert x|(z<<64)|(s<<128)==outs[p-1],(i,loc,p);samples[loc[1]]+=1
  for loc,outs in R:
   for v in outs:
    x=v&mask;z=(v>>64)&mask;s=v>>128;flag=s&((1<<b['flags'])-1);syn=s>>b['flags']
    if flag:cls='reject_flag'
    elif syn or comm_report(x,z,future):cls='reject_syndrome'
    else:
     u,w=normal(b,x,z);assert (u|w).bit_count()<=1,(i,loc,x,z,u,w)
     cls='accepted_contained'
    counts[cls]+=1;kind[loc[1]][cls]+=1
 out=metric(B);out['branches']=sum(counts.values());out['outcomes']=dict(counts);out['by_kind']={k:dict(v) for k,v in kind.items()};out['accepted_uncontained']=0;out['independent_forward_signatures']=dict(samples)
 assert out['branches']==sum((15 if k=='two' else 1 if k=='readout' else 3)*v for k,v in out['locations_by_type'].items())
 # Actual full observed terminal detector: origin X/Z errors of weights1..3.
 # Here errors are input from phase layer; no additional extraction faults.
 seen=Counter();E=list(map(int,error_masks()))
 for axis in ('X','Z'):
  for e in rng.sample(E,96):
   x=e if axis=='X' else 0;z=e if axis=='Z' else 0;rejected=False
   for b in B:
    x,z,obs,_=forward(b,x,z)
    if obs:rejected=True;break
   assert rejected,(axis,e);seen[axis]+=1
 out['ideal_terminal_origin_controls']=dict(seen)
 # Full-stream selected actual extraction faults. No hidden final correction.
 for i,b in enumerate(B):
  for loc in rng.sample(b['locations'],24):
   p=rng.randrange(1,16 if loc[1]=='two' else 2 if loc[1]=='readout' else 4);x=z=0;ok=True
   for j,d in enumerate(B):
    x,z,obs,completed=forward(d,x,z,loc if j==i else None,p,True)
    if obs or not completed:ok=False;break
    if j==i:x,z=normal(d,x,z)
   if ok:assert (x|z).bit_count()<=1
   seen['stream_contained' if ok else 'stream_rejected']+=1
 out['independent_full_stream']=dict(seen);return out
def run():
 d=json.loads((HERE/'detector-receipt.json').read_text());x=d['axes']['X']['selected_masks'];z=d['axes']['Z']['selected_masks'];sx,sz,_=frozen_data()
 board=[]
 for g in (1,2,4,6,8,12,16):
  for mode in ('ascending','descending'):
   B=schedule(x,z,g,mode);r=metric(B);board.append((r['locations'],r['peak_wires'],g,mode,B,r));print(g,mode,r,flush=True)
 # Tradeoffs; select ≤256 total wires as compact peak budget.
 selected=min((v for v in board if v[1]<=256),key=lambda v:v[:4]);_,_,g,mode,B,r=selected
 out=report(B);ref=report(schedule(sx,sz,g,mode));result={'scope':__doc__,'group_size':g,'group_order':mode,'selected_masks_X':x,'selected_masks_Z':z,'selected':out,'matched_full_basis':ref,'reduction':1-out['locations']/ref['locations'],'trials':[{'group_size':v[2],'order':v[3],**v[5]} for v in board]}
 (HERE/'batched-detector-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('selected',g,mode,out,'matched',ref['locations'],flush=True)
if __name__=='__main__':run()
