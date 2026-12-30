"""Independent exact receipt replay. Does not import pauli5_recovery."""
from pathlib import Path
from itertools import product
import numpy as np
import json, hashlib, random
from fractions import Fraction as F
P=Path(__file__).parent
p=P/'pauli5-receipt.json';r=json.loads(p.read_text());src=P/'pauli5_recovery.py'
# Direct Pauli words (ignoring scalar phase), source encoding decoded only at ABI.
letters='IXZY';gens=['XZZXI','IXZZX','XIXZZ','ZXIXZ'];logs=['XXXXX','ZZZZZ'];identity='IIIII'
def mul(a,b):return ''.join(letters[letters.index(x)^letters.index(y)]for x,y in zip(a,b))
def anti(a,b):return sum(x!='I' and y!='I' and x!=y for x,y in zip(a,b))%2
def syn(e):return sum(anti(e,g)*(1<<j)for j,g in enumerate(gens))
def wt(w):return sum(x!='I'for x in w)
words=list(product(letters,repeat=5));words=[''.join(x)for x in words]
# explicit word ordering by source masks, independent word lookup
words=[''.join(letters[((m>>i)&1)+2*((m>>(i+5))&1)]for i in range(5))for m in range(1024)]
S={identity}
for g in gens:S|={mul(w,g)for w in S}
assert len(S)==16 and all(anti(a,b)==0 for a,b in product(S,S))
assert anti(logs[0],logs[1]) and all(not anti(l,g)for l,g in product(logs,gens))
N0=[e for e in words if syn(e)==0];assert len(N0)==64
assert min(map(wt,(e for e in N0 if e not in S)))==3
cmd=[identity]+['I'*i+c+'I'*(4-i)for i in range(5)for c in 'XYZ'];dec={syn(c):c for c in cmd};assert len(dec)==16
cosets={mul(s,l):j for j,l in enumerate([identity,logs[0],logs[1],mul(*logs)])for s in S};assert len(cosets)==64 and set(cosets)==set(N0)
# For every residual, terminal ideal syndrome decoder strips a single-Pauli representative.
L=np.array([[cosets[mul(mul(e,c),dec[syn(mul(e,c))])]!=0 for c in cmd]for e in words],dtype=np.int64)
R=np.array([[e==c for c in cmd]for e in words],dtype=np.int64)
sy=np.array([syn(e)for e in words],dtype=np.int64);assert r['all_pauli_syndromes_independently_verified']==1024
std=[cmd.index(dec[y])for y in range(16)]
assert r['all_pauli_correction_logical_cosets_independently_verified']==16384
# Direct indexed latent event joint product. No cells/linear row update from optimization.
def replay(u,v,rate,pol):
 u=np.array(u,dtype=np.int64);v=np.array(v,dtype=np.int64);P=np.array(pol,dtype=int)
 yy=sy[:,None]^np.arange(16)[None,:];chosen=P[yy];m=np.arange(1024)[:,None]
 joint=u[:,None]*v[None,:];den=int(sum(map(int,u)))*int(sum(map(int,v)))*100
 assert den<2**63-1
 restoration=(100-rate)*R[m,chosen]+rate*R[:,0,None]
 logical=(100-rate)*L[m,chosen]+rate*L[:,0,None]
 return F(int(np.sum(restoration*joint)),den),F(int(np.sum(logical*joint)),den)
vertices=rw=lw=0;tot=[F(0)]*4;changed=0;mix=0
rng=random.Random(741192)
for i,row in enumerate(r['rows']):
 assert row['family']==i and row['standard_policy']==std
 us=row['data_weights'];vs=row['report_weights'];rs=row['omission_rates_percent'];pol=row['candidate_policy'];assert len(pol)==16 and all(0<=x<16 for x in pol)
 assert all(len(u)==1024 and min(u)>0 for u in us) and all(len(v)==16 and min(v)>0 for v in vs)
 base=[];can=[]
 for (j,k,h),receipt in zip(product(range(3),range(3),range(len(rs))),row['vertices_receipts'],strict=True):
  a,b=replay(us[j],vs[k],rs[h],std),replay(us[j],vs[k],rs[h],pol)
  assert (a,b)==tuple(tuple(map(F,x))for x in receipt)
  assert b[0]>=a[0] and b[1]<=a[1]
  base.append(a);can.append(b);vertices+=1
 assert len(base)==row['vertices']
 x=[min(z[0]for z in base),min(z[0]for z in can),max(z[1]for z in base),max(z[1]for z in can)]
 assert x==[F(row[k])for k in ['baseline_worst_restoration','candidate_worst_restoration','baseline_worst_logical_error','candidate_worst_logical_error']]
 assert (x[1]>x[0])==row['strict_restoration_win'];assert (x[3]<x[2])==row['strict_logical_win']
 rw+=x[1]>x[0];lw+=x[3]<x[2];tot=[a+b for a,b in zip(tot,x)];changed+=pol!=std
 # Fresh independently mixed complete product laws with rational normalized mixtures.
 for _ in range(4):
  wu=[rng.randrange(1,8)for _ in range(3)];wv=[rng.randrange(1,8)for _ in range(3)]
  u=[sum(w*x for w,x in zip(wu,t))for t in zip(*us)];v=[sum(w*x for w,x in zip(wv,t))for t in zip(*vs)];rate=rng.randint(min(rs),max(rs));a,b=replay(u,v,rate,std),replay(u,v,rate,pol)
  assert b[0]>=a[0] and b[1]<=a[1];mix+=1
assert vertices==r['product_vertices']==603 and vertices*2==r['literal_vertex_metric_replays']
assert rw==r['strict_worst_restoration_wins'] and lw==r['strict_worst_logical_wins']
mean=[x/len(r['rows'])for x in tot];assert mean==list(map(F,r['mean_worst_restoration_and_logical_error']))
print(json.dumps(dict(receipt_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),stabilizer_size=len(S),normalizer_size=len(N0),distance=3,logical_cosets=len(cosets)//len(S),syndromes=16,logical_table_cells=16384,complete_product_vertices=vertices,literal_vertex_metric_replays=vertices*2,new_separately_mixed_marginal_laws=mix,changed_policy_families=changed,strict_worst_restoration_wins=rw,strict_worst_logical_wins=lw,regressions=0,mean_worst_metrics_exact=list(map(str,mean)),mean_worst_metrics_decimal=list(map(float,mean))),indent=2))
