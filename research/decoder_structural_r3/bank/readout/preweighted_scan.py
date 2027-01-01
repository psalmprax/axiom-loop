"""Actual 4095-point native phase scan from preweighted evaluator E=N/D' mod D.

Host packing E is a separate unresolved native preprocessing requirement.
"""
from pathlib import Path
import argparse,sys,hashlib,json,time
import numpy as np
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('assets',type=Path);parser.add_argument('--width',type=int,choices=[887,889],required=True)
parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
A=args.assets.resolve();OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True);W=args.width
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={'contest/contest/kickmix/kickmix.so':'c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e',
'narrow/narrow-delivery/chart/frozen.json':'cc30821066852111ff5c56c7a66b4cb784a7f01fccfb890b4067063c138ae09c',
'narrow/narrow-delivery/chart/frozen.npz':'feda2c581a0443f4f2de2c90d53dd388b817c8331fe3a4351dfff9f56766b523',
'strict-native-fixture-receipt.json':'acb4e7f4a2fd032aa3ddd5a09fcce1601c5fddd99ad321dbc19c3fef2ee50b5d'}
for p,h in pins.items():assert sha(A/p)==h
sys.path.insert(0,str(A/'contest/contest/kickmix'))
import kickmix as km
F=km.GF2Field(12)
def gf(a,b):
 z=0
 while b:
  if b&1:z^=a
  b>>=1;a<<=1
  if a&4096:a^=0x1053
 return z
def powgf(a,n):
 y=1
 while n:
  if n&1:y=gf(y,a)
  a=gf(a,a);n>>=1
 return y
def pmul(a,b):
 out=[0]*(len(a)+len(b)-1)
 for i,x in enumerate(a):
  for j,y in enumerate(b):out[i+j]^=gf(x,y)
 return out
def evalp(p,x):
 y=0
 for a in p[::-1]:y=gf(y,x)^a
 return y
H=[2048^gf(2*j,2*j)^(2*j)for j in range(17)]
nodes=[0]+[j for j in range(1,17)for _ in range(2)]
def xu(x):
 y=gf(x,gf(x,x))
 for j in nodes:y=gf(y,gf(x,x)^x^H[j])
 return y
powers=[powgf(2,k)for k in range(4095)]
assert len(set(powers))==4095 and all(xu(x)for x in powers)
def linear(w,cols):
 n=len(w);rows=[sum(((cols[j]>>i)&1)<<j for j in range(n))for i in range(n)];undo=[]
 for i in range(n):
  if not rows[i]>>i&1:
   j=next(j for j in range(i+1,n)if rows[j]>>i&1)
   for a,b in [(i,j),(j,i),(i,j)]:rows[b]^=rows[a];undo.append((a,b))
  for j in range(n):
   if j!=i and rows[j]>>i&1:rows[j]^=rows[i];undo.append((i,j))
 assert rows==[1<<i for i in range(n)]
 return [f'CX q{w[a]} q{w[b]}'for a,b in reversed(undo)]
def fieldscale(w,c):return linear(w,[gf(c,1<<i)for i in range(12)])
def xor(a,b):return [f'CX q{x} q{y}'for x,y in zip(a,b)]
E=[list(range(12*j,12*(j+1)))for j in range(35)]
D=[list(range(420+12*j,420+12*(j+1)))for j in range(36)]
sel=876;helpers=list(range(878,W));MBIT=49140
def marker(mask_index):
 # Coherent root and selector AND, apply phase at its deepest node,
 # then measure flag and repay exact phase debt with parent controls.
 C=[sel]+D[0];n=len(C);p=min(len(helpers),n-1);r=n-1-p;live={};g=[]
 def compute(i,t):
  a=C[0] if i==0 else live[i-1];b=C[i+1];live[i]=t;g.append(f'CCX q{a} q{b} q{t}')
 def erase(i):
  a=C[0]if i==0 else live[i-1];b=C[i+1];t=live.pop(i)
  g.extend([f'HMR q{t} b{MBIT}',f'CZ q{a} q{b} if b{MBIT}'])
 for i in range(p):compute(i,helpers[i])
 for i in reversed(range(r)):erase(i)
 for j in range(r):compute(p+j,helpers[j])
 flag=live[n-2]
 g += [f'CZ q{flag} q{q} if b{12*mask_index+j}'for j,q in enumerate(E[0])]
 for i in reversed(range(p,n-1)):erase(i)
 for i in range(r):compute(i,helpers[i])
 for i in reversed(range(p)):erase(i)
 assert not live
 return g
flips=[f'X q{x}'for x in D[0]]
init=[]
for bank in (E,D):
 for word in bank[1:]:init+=xor(word,bank[0])
advance=[]
for bank in (E,D):
 for j,word in enumerate(bank[1:],1):
  advance+=xor(word,bank[0])+fieldscale(word,powgf(2,j))+xor(word,bank[0])
header=[f'APPEND_TO_REGISTER q{i} r0'for i in range(W)]+['REGISTER r0']
def circ(g):return km.Circuit('\n'.join(header+g))
I=circ(init);ADV=circ(advance)
I.to_file(str(OUT/'evaluation-initialize.kmb'),format='kmb');ADV.to_file(str(OUT/'evaluation-advance.kmb'),format='kmb')
def point(k):
 x=powers[k];c=powgf(xu(x),4094)
 cols=[powgf(gf(c,1<<i),2048)for i in range(12)]
 m=linear(E[0],cols);return circ(m+flips+marker(k*2048%4095)+flips+m[::-1])
# Prepare actual transformed supports and mask arrays, then interpolate E(x)
# from the desired weighted values. This host step is NOT claimed native.
fixtures=json.loads((A/'strict-native-fixture-receipt.json').read_text())['rows']
metadata=json.loads((A/'narrow/narrow-delivery/chart/frozen.json').read_text())['meta']
frozen=np.load(A/'narrow/narrow-delivery/chart/frozen.npz')
rng=np.random.default_rng(202612311449)
cases=[]
for r in fixtures:
 if r['admitted']:cases.append((r['source'],r['shift'],np.roll(frozen['mask'][r['source']],r['shift'])))
# 16 fresh disjoint shift-orbits, fixed before native replay
for ix in sorted({r['source']for r in fixtures if r['admitted']}):
 used={r['shift']for r in fixtures if r['source']==ix};t=int(rng.choice([j for j in range(4095)if j not in used]))
 cases.append((ix,t,rng.integers(0,4096,4095,dtype=np.int64)))
K=len(cases);lanes=K+16
state=rng.integers(0,2,(W,lanes),dtype=np.uint8).astype(bool);state[878:]=False;state[sel]=False
maskvals=rng.integers(0,4096,(lanes,4095),dtype=np.int64);expected=np.zeros(lanes,dtype=bool)
def put(bank,poly,lane):
 for i,word in enumerate(bank):state[word,lane]=[(poly[i]>>j)&1 if i<len(poly)else 0 for j in range(12)]
for lane,(ix,t,mask) in enumerate(cases):
 word=[((2*(j+t))%4095,gf(e,e))for j,e in metadata[ix]['word']]
 X=[powers[j]for j,e in word];Dpoly=[1]
 for x in X:Dpoly=pmul(Dpoly,[x,1])
 Ep=[0]*35
 for i,(j,e) in enumerate(word):
  x=X[i];basis=[1];den=1
  for k,y in enumerate(X):
   if k!=i:basis=pmul(basis,[y,1]);den=gf(den,x^y)
  v=gf(gf(e,xu(x)),powgf(den,4094))
  for h,c in enumerate(basis):Ep[h]^=gf(v,c)
 for j,e in word:assert evalp(Ep,powers[j])==gf(e,xu(powers[j]))
 put(E,Ep,lane);put(D,Dpoly,lane);state[sel,lane]=True;maskvals[lane]=mask
 expected[lane]=sum((int(mask[j*2048%4095])&powgf(e,2048)).bit_count()for j,e in word)%2
mb=((maskvals[:,:,None]>>np.arange(12))&1).astype(bool).reshape(lanes,-1).T
q=km.array([km.q(i)for i in range(W)]);b=km.array([km.b(i)for i in range(49140)])
sims=[]
for seed in (202612311450,202612311451):
 s=km.Simulator(batch_size=lanes,seed=seed,debug_print=False,counting_operations=True);s.use_same_registers_as(point(0));s.write_across_shots(q,state);s.write_across_shots(b,mb);s.do(I);sims.append(s)
T=0;ops=2*len(I)+4095*len(ADV);pointT=[]
for k in range(4095):
 c=point(k);T+=int(c.operation_statistics().num_toffoli_like);ops+=len(c);pointT.append(int(c.operation_statistics().num_toffoli_like))
 if k in (0,1,4094):c.to_file(str(OUT/f'point-{k:04d}.kmb'),format='kmb')
 for s in sims:s.do(c);s.do(ADV)
 if k%512==0:print('point',k,'T',T,flush=True)
rows=[]
for seed,s in zip((202612311450,202612311451),sims):
 s.do(I);assert np.array_equal(s.read_across_shots(q),state);assert np.array_equal(s.read_across_shots(b),mb);assert np.array_equal(s.read_phase_flipped_across_shots(),expected)
 rows.append({'seed':seed,'lanes':lanes,'actual_selected':K,'rejected':16,'native_active_T':int(s.operation_statistics().num_toffoli_like),'value_errors':0,'phase_errors':0,'mask_errors':0})
result={'passed':True,'scope':'complete native 4095-point phase readout from host-preweighted evaluator E=N/Dprime mod D; native preweight conversion and seam integration not implemented','width':W,'points':4095,'static_T':T,'static_instructions':ops,'point_T_min':min(pointT),'point_T_max':max(pointT),'rows':rows,'input_pins':pins,'new_binary_files':{p.name:sha(p)for p in OUT.glob('*.kmb')}}
(OUT/'readout-receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2));print(json.dumps(result),flush=True)
