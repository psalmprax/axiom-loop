"""Exact local all-distinct-two-location cat extraction fault census.

Accepted residual weight reduced modulo this check's full stabilizer.
GHZ cat ancillas couple once each to data, full or sparse-plus even parity
verification sweeps precede data interaction. Explicit model: post-CX/CZ,
H/prep and active idle Pauli faults, reporting bit flips. Pair branches
distinct categorical locations; no simultaneous extra faults.
"""
import json,argparse,subprocess,tempfile,math,time,random,itertools
from pathlib import Path
from collections import Counter
from select_flags_plus import choose_plus
from select_flags import choose

def build(w,axis,scheme,sweeps,masks_override=None):
 layers=[];cat=list(range(w,2*w));n=2*w;flags=0
 def add(l):
  if l:
   qs=[q for op,*v in l for q in (v[:1] if op in ('MX','MZ') else v)]
   assert len(set(qs))==len(qs)
   layers.append(l)
 add([('P0',q) for q in cat]);add([('H',cat[0])])
 for k in range(math.ceil(math.log2(w))):add([('CX',cat[i],cat[i+(1<<k)]) for i in range(min(1<<k,w)) if i+(1<<k)<w])
 masks=tuple((3<<j) for j in range(w-1)) if scheme=='full' else choose_plus(w) if scheme=='plus' else choose(w) if scheme=='sparse' else ()
 if masks_override is not None:masks=tuple(masks_override)
 for _ in range(sweeps):
  v=list(range(n,n+len(masks)));n+=len(v)
  add([('P0',q) for q in v]);pending=[(cat[i],q) for q,m in zip(v,masks) for i in range(w) if m>>i&1]
  while pending:
   used=set();o=[];rest=[]
   for a,b in pending:
    if a in used or b in used:rest.append((a,b));continue
    used.update((a,b));o.append(('CX',a,b))
   add(o);pending=rest
  add([('MZ',q,flags+i) for i,q in enumerate(v)]);flags+=len(v)
 add([('CX' if axis=='X' else 'CZ',a,q) for q,a in enumerate(cat)])
 add([('MX',a,flags) for a in cat])
 return layers,n,flags

def idles(layers,w,universal=False):
 alive=set(range(w));out=[]
 for layer in layers:
  for op,*q in layer:
   if op=='P0':alive.add(q[0])
  occupied={x for op,*q in layer for x in (q[:1] if op in ('MX','MZ') else q)}
  measured={q[0] for op,*q in layer if op in ('MX','MZ')}
  out.append(tuple(sorted(alive-measured if universal else alive-occupied)))
  for q in measured:alive.remove(q)
 assert alive==set(range(w));return out

def signatures(layers,n,w,flags,universal=False):
 X=[(1<<i) if i<w else 0 for i in range(n)];Z=[(1<<(w+i)) if i<w else 0 for i in range(n)];out=[]
 idle=idles(layers,w,universal)
 for l in range(len(layers)-1,-1,-1):
  for q in idle[l]:out.append(((l,'idle',q),(X[q],Z[q],X[q]^Z[q])))
  for op,*q in layers[l]:
   a=q[0]
   if op in ('MX','MZ'):
    b=q[1];flag=1<<(2*w+b) if b<flags else 0
    out.append(((l,'readout',a),(flag,)))
    if op=='MX':X[a]=0;Z[a]=flag
    else:X[a]=flag;Z[a]=0
   elif op=='P0':
    out.append(((l,'prep',a),(X[a],Z[a],X[a]^Z[a])));X[a]=Z[a]=0
   elif op=='H':
    out.append(((l,'single',a),(X[a],Z[a],X[a]^Z[a])));X[a],Z[a]=Z[a],X[a]
   else:
    b=q[1];A=(0,X[a],Z[a],X[a]^Z[a]);B=(0,X[b],Z[b],X[b]^Z[b])
    out.append(((l,'two',a,b),tuple(A[i]^B[j] for i in range(4) for j in range(4) if i or j)))
    if op=='CX':X[a]^=X[b];Z[b]^=Z[a]
    else:X[a]^=Z[b];X[b]^=Z[a]
 return out

def forward(layers,w,flags,loc,p):
 l,kind,*qs=loc;x=z=f=0
 if kind=='two':
  i,j=divmod(p,4);a,b=qs;x=((i&1)<<a)|((j&1)<<b);z=((i>>1)<<a)|((j>>1)<<b)
 elif kind=='readout':
  q=qs[0];op,_,b=next(g for g in layers[l] if g[0] in ('MX','MZ') and g[1]==q)
  if b<flags:f^=1<<b
 else:q=qs[0];x=(p&1)<<q;z=(p>>1)<<q
 for layer in layers[l+1:]:
  for op,*q in layer:
   a=q[0]
   if op=='CX':
    b=q[1]
    if x>>a&1:x^=1<<b
    if z>>b&1:z^=1<<a
   elif op=='CZ':
    b=q[1]
    if x>>a&1:z^=1<<b
    if x>>b&1:z^=1<<a
   elif op=='H':
    if (x>>a^z>>a)&1:x^=1<<a;z^=1<<a
   elif op=='P0':x&=~(1<<a);z&=~(1<<a)
   elif op in ('MX','MZ'):
    if q[1]<flags and ((z if op=='MX' else x)>>a)&1:f^=1<<q[1]
    x&=~(1<<a);z&=~(1<<a)
 full=(1<<w)-1
 return (x&full)|((z&full)<<w)|(f<<(2*w))

def census(exe,w,axis,scheme,sweeps,universal=False,masks_override=None,check_samples=128):
 layers,n,flags=build(w,axis,scheme,sweeps,masks_override);s=signatures(layers,n,w,flags,universal);full=(1<<w)-1
 rng=random.Random(93881);checked=0
 for loc,outs in rng.sample(s,min(check_samples,len(s))):
  p=rng.randrange(1,len(outs)+1);assert forward(layers,w,flags,loc,p)==outs[p-1];checked+=1
 lines=[f'{w} {int(axis=="Z")} {len(s)}']
 for loc,outs in s:
  lines.append(str(len(outs))+' '+' '.join(str(v) for o in outs for v in (o&full,(o>>w)&full,o>>(2*w))))
 raw=subprocess.check_output([str(exe)],input='\n'.join(lines)+'\n',text=True).splitlines()
 a,b=[list(map(int,x.split())) for x in raw[:2]]
 h1,h2=[list(map(int,x.split())) for x in raw[2:4]]
 wit=list(map(int,raw[4].split()));witness=None
 if wit[0]>=0:
  i,a0,j,b0=wit;u=s[i];v=s[j]
  assert forward(layers,w,flags,u[0],a0+1)==u[1][a0] and forward(layers,w,flags,v[0],b0+1)==v[1][b0]
  q=u[1][a0]^v[1][b0];assert q>>(2*w)==0
  witness={'locations':[u[0],v[0]],'branches':[a0+1,b0+1],'data_x':q&full,'data_z':(q>>w)&full}
 return {'weight':w,'axis':axis,'universal_boundary_idle_overapproximation':universal,'scheme':scheme,'sweeps':sweeps,'layers':len(layers),'ancillas':n-w,'verification_bits':flags,'locations':dict(Counter(loc[1] for loc,o in s)),'single_total':a[0],'single_flags':a[1],'single_bad':a[2],'single_max':a[3],'single_hist':h1,'pair_total':b[0],'pair_flags':b[1],'pair_bad':b[2],'pair_max':b[3],'pair_hist':h2,'witness':witness,'independent_forward_checks':checked}

def main(basis,out):
 d=json.loads(Path(basis).read_text());weights={a:sorted(set(int(x).bit_count() for x in d['proof'][a]['new_basis'])) for a in ('X','Z')}
 t=time.monotonic();rows=[]
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'census';subprocess.run(['g++','-O3','-march=native','-std=c++17',str(Path(__file__).with_name('local_twofault.cpp')),'-o',str(exe)],check=True)
  for axis,ws in weights.items():
   for w in ws:
    for mode,sweeps in [('none',0),('sparse',1),('full',1),('plus',1)]:
     a=census(exe,w,axis,mode,sweeps,True);rows.append(a)
     print(axis,w,mode,sweeps,'events',a['pair_total'],'bad',a['pair_bad'],'max',a['pair_max'],flush=True)
     Path(out).write_text(json.dumps({'scope':__doc__,'rows':rows,'elapsed_s':time.monotonic()-t},indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('basis');p.add_argument('out');a=p.parse_args();main(a.basis,a.out)
