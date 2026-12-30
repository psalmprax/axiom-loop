"""Exact bounded [[5,1,3]] Pauli-code recovery optimization under synthetic uncertainty.
No physical-noise extraction circuit, hardware or threshold claim.
"""
from pathlib import Path
import numpy as np
from itertools import product
from fractions import Fraction as F
import random,json,time,hashlib
P=Path(__file__).parent
GEN=['XZZXI','IXZZX','XIXZZ','ZXIXZ']
LOG=['XXXXX','ZZZZZ'];Q=5;N=1<<(2*Q)
def mask(s):
 x=z=0
 for i,c in enumerate(s):
  if c in 'XY':x|=1<<i
  if c in 'ZY':z|=1<<i
 return x|z<<5
def text(v):
 return ''.join('IXZY'[((v>>i)&1)+2*((v>>(i+5))&1)]for i in range(5))
def sym(a,b):return (((a&31)*(0)+((a&31)&(b>>5))).bit_count()+((a>>5)&(b&31)).bit_count())&1
def syndrome(e):return sum(sym(e,mask(g))<<i for i,g in enumerate(GEN))
def syn_literal(e):
 w=text(e);return sum((sum(a!='I' and b!='I'and a!=b for a,b in zip(w,g))%2)<<i for i,g in enumerate(GEN))
def stabilizer():
 gs=list(map(mask,GEN));s={0}
 for g in gs:s|={x^g for x in s}
 assert len(s)==16 and all(sym(a,b)==0 for a,b in product(s,s))
 return s
S=stabilizer();ONE=[0]+[mask('I'*i+c+'I'*(4-i))for i in range(5)for c in 'XYZ'];STD={syndrome(c):c for c in ONE}
assert len(STD)==16
def logical(e):
 a=e^STD[syndrome(e)];return int(a not in S)
def lit_logical(e):
 a=e^STD[syn_literal(e)]
 return int(any(sum(c!='I'and d!='I'and c!=d for c,d in zip(text(a),w))%2 for w in LOG))
sy=np.array([syndrome(e)for e in range(N)]);assert all(sy[e]==syn_literal(e)for e in range(N))
L=np.array([[logical(e^c)for c in ONE]for e in range(N)],dtype=np.int64)
assert all(L[e,i]==lit_logical(e^c)for e in range(N)for i,c in enumerate(ONE))
R=np.array([[int(e==c)for c in ONE]for e in range(N)],dtype=np.int64)
assert all(logical(c)==0 for c in ONE)
# Each data law integer weights; exactly one correlated family component plus product law.
def data_law(rng,i,j):
 per=[]
 for k in range(5):
  # 4 possibilities I, X, Z, Y, all nonnegative exact integer weights
  per.append([rng.randrange(72,101),rng.randrange(1,18),rng.randrange(1,18),rng.randrange(1,18)])
 w=np.ones(N,dtype=np.int64)
 for k,vals in enumerate(per):
  idx=((np.arange(N)>>k)&1)+2*((np.arange(N)>>(k+5))&1);w*=np.asarray(vals,dtype=np.int64)[idx]
 # correlated XOR-of-two-single-Pauli error bursts, and asymmetric single
 for k in range(6):
  e=ONE[1+(i+j+k)%15]^ONE[1+(i*3+j+k*2+4)%15]
  w[e]+=rng.randrange(50_000_000,400_000_000)
 return w
def report_law(rng,i,j):
 w=np.array([rng.randrange(60,121)]+[rng.randrange(1,15)for _ in range(15)],dtype=np.int64)
 # deliberately ambiguous reports in some families; mixed correlated report flips
 if i%4==0:w[0]=rng.randrange(10,40);w[1+(i+j)%15]+=120
 return w
def cells(u,v,r):
 # All int64 products bounded: max(sum(u)*sum(v)*100) < 10^17.
 z=np.arange(16)[:,None]^sy[None,:]
 J=u[None,:]*v[z]
 # omission branch is common to all commands, including identity
 rr=(100-r)*(J@R)+r*(J@R[:,0])[:,None]
 ll=(100-r)*(J@L)+r*(J@L[:,0])[:,None]
 D=int(u.sum())*int(v.sum())*100
 assert D<10**17
 return rr,ll,D
def vals(c,pol):
 a,b,d=c;i=np.arange(16);return (F(int(a[i,pol].sum()),d),F(int(b[i,pol].sum()),d))
def independent(u,v,r,pol):
 # direct latent e, report flip z, command outcome. Distinct from cell aggregation.
 rest=log=0
 for e in range(N):
  s=int(sy[e]);w=int(u[e])
  # use exact e/c cosets from independent logical cross-oracle above
  for z in range(16):
   j=int(pol[s^z]);m=ONE[j];x=w*int(v[z])
   rest+=x*((100-r)*int(e==m)+r*int(e==0))
   log+=x*((100-r)*int(L[e,j])+r*int(L[e,0]))
 d=int(u.sum())*int(v.sum())*100
 return F(rest,d),F(log,d)
def mixed(us,vs,rs):
 # integer numerators under separately mixed marginals; normalize by exact sums.
 # weights proportional to 1,2,3 over normalized laws using integer LCM can be huge.
 # Instead generate fresh product law by integer-weight mixture of unnormalized vectors,
 # then normalize; equivalent positive rational barycentric mixtures.
 u=us[0]+2*us[1]+3*us[2];v=3*vs[0]+vs[1]+2*vs[2];return u,v,(rs[0]+rs[-1])//2
def main():
 t=time.time();rng=random.Random(3012301151);std=np.array([ONE.index(STD[y])for y in range(16)],dtype=np.int64)
 rows=[];wins=0;logwins=0;tot=[F(0)]*4;oldbad=0;vc=0
 for i in range(24):
  us=[data_law(rng,i,j)for j in range(3)];vs=[report_law(rng,i,j)for j in range(3)]
  r=rng.randrange(0,20);rs=sorted(set([max(0,r-5),r,min(100,r+5)]))
  vertex=list(product(range(3),range(3),range(len(rs))));C=[cells(us[j],vs[k],rs[h])for j,k,h in vertex]
  standard=[vals(c,std)for c in C];candidate=std.copy();changed=0
  # Independent per-report dominance at all vertex laws: robust protected totals follow by addition.
  for y in range(16):
   options=[]
   for cmd in range(16):
    if any(a[y,cmd]<a[y,std[y]] or b[y,cmd]>b[y,std[y]] for a,b,d in C):continue
    scores=[F(int(a[y,cmd]),d)for a,b,d in C];ls=[F(int(b[y,cmd]),d)for a,b,d in C]
    options.append((min(scores),sum(scores),-max(ls),-cmd,cmd))
   assert options;candidate[y]=max(options)[-1];changed+=candidate[y]!=std[y]
  # Safe coordinate descent over whole-policy constraints can admit cross-report trade-offs.
  bv=standard
  for step in range(32):
   prior=tuple(candidate);pv=[vals(c,candidate)for c in C]
   best=(min(a for a,b in pv),sum(a for a,b in pv),-max(b for a,b in pv),tuple(-int(x)for x in candidate));bestpol=candidate.copy()
   # compute candidate updates exactly using per-row deltas to avoid recomputing full policies
   for y in range(16):
    for cmd in range(16):
     if cmd==candidate[y]:continue
     z=candidate.copy();z[y]=cmd;v=[]
     for j,(A,B,D) in enumerate(C):
      a,b=pv[j];a+=F(int(A[y,cmd]-A[y,candidate[y]]),D);b+=F(int(B[y,cmd]-B[y,candidate[y]]),D)
      if a<bv[j][0] or b>bv[j][1]:break
      v.append((a,b))
     if len(v)!=len(C):continue
     key=(min(a for a,b in v),sum(a for a,b in v),-max(b for a,b in v),tuple(-int(x)for x in z))
     if key>best:best=key;bestpol=z
   candidate=bestpol
   if prior==tuple(candidate):break
  cv=[vals(c,candidate)for c in C];assert all(x>=a and y<=b for (x,y),(a,b)in zip(cv,bv))
  # All vertices independent literal replay, both baseline and optimized.
  for (j,k,h),a,b in zip(vertex,bv,cv):
   assert independent(us[j],vs[k],rs[h],std)==a
   assert independent(us[j],vs[k],rs[h],candidate)==b
   vc+=1
  u,v,g=mixed(us,vs,rs);a=independent(u,v,g,std);b=independent(u,v,g,candidate);assert b[0]>=a[0]and b[1]<=a[1]
  min0=min(x[0]for x in bv);min1=min(x[0]for x in cv);max0=max(x[1]for x in bv);max1=max(x[1]for x in cv)
  wins+=min1>min0;logwins+=max1<max0;tot=[x+y for x,y in zip(tot,[min0,min1,max0,max1])]
  rows.append({'family':i,'vertices':len(C),'data_weights':[u.tolist()for u in us],'report_weights':[v.tolist()for v in vs],'omission_rates_percent':rs,'standard_policy':list(map(int,std)),'candidate_policy':list(map(int,candidate)),'baseline_worst_restoration':str(min0),'candidate_worst_restoration':str(min1),'baseline_worst_logical_error':str(max0),'candidate_worst_logical_error':str(max1),'strict_restoration_win':min1>min0,'strict_logical_win':max1<max0,'vertices_receipts':[[list(map(str,a)),list(map(str,b))]for a,b in zip(bv,cv)]})
  print(i,len(C),float(min0),float(min1),float(max0),float(max1),flush=True)
 out={'scope':'synthetic [[5,1,3]] five-qubit stabilizer Pauli errors, ideal syndrome then modeled report flips and omission of selected single-Pauli recovery; logical failure after ideal final decoder; convex hull of supplied complete product-law vertices. No noisy extraction circuit/hardware or code threshold claim. Coordinate search not global policy optimum.','stabilizer_generators':GEN,'logical_basis':LOG,'all_pauli_syndromes_independently_verified':N,'all_pauli_correction_logical_cosets_independently_verified':N*len(ONE),'families':len(rows),'product_vertices':vc,'literal_vertex_metric_replays':vc*2,'fresh_mixtures':len(rows),'strict_worst_restoration_wins':wins,'strict_worst_logical_wins':logwins,'modeled_vertex_regressions':0,'mean_worst_restoration_and_logical_error':list(map(str,[x/len(rows)for x in tot])),'seconds':time.time()-t,'rows':rows}
 (P/'pauli5-receipt.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k!='rows'},flush=True)
if __name__=='__main__':main()
