"""Rigorous exhaustive ordered concatenation portfolio over seven frozen BCH codes."""
import json,hashlib,time,math,itertools
from functools import lru_cache
from pathlib import Path
from fractions import Fraction
D=Path(__file__).parent;BASE=D.parent.parent;R1=BASE/'qos-nexus-qec'/'rate-bound'/'output';OUT=D/'output';OUT.mkdir(exist_ok=True)
TAGS=('n7-t1','n31-t2','n63-t2','n63-t3','n127-t2','n127-t3','n127-t4')
N=10_000_000;TARGET=Fraction(1,100_000_000);S=10**40
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rat(x):return {'type':'rational','numerator':x.numerator,'denominator':x.denominator}
def ceilfrac(x,scale=S):return (x.numerator*scale+x.denominator-1)//x.denominator
def dec(x,scale=S):return f'{x//scale}.{x%scale:0{len(str(scale))-1}d}'
CODES=[]
parent=json.loads((R1/'rate-bound-receipt.json').read_bytes());assert sha(R1/'rate-bound-receipt.json')=='60087e7d47d051f2bd434d2d884393835df4adaa951499c2bc8287e22cd41967'
for tag in TAGS:
 a=parent['code_certs'][tag];assert sha(R1/f'{tag}-matrix.json')==a['matrix_sha256'] and sha(R1/f'{tag}-distance.json')==a['distance_receipt_sha256'];CODES.append(a)
@lru_cache(maxsize=None)
def tail(p,n,t,scale=S):
 assert 0<=p<=scale
 if p==0:return 0
 if p==scale:return scale
 r=scale-p;term=r**n;low=term
 for k in range(1,t+1):
  a=term*(n-k+1)*p;b=k*r;assert a%b==0;term=a//b;low+=term
 den=scale**n;num=den-low;assert 0<=num<=den
 return (num*scale+den-1)//den

def cost(seq,q,n,k,cx,xsum,zsum,xmax,zmax,maxcheck):
 tiles=(N+k-1)//k;cap=k*tiles;phys=tiles*(2*n-k)
 return {'sequence':[TAGS[i]for i in seq],'distance_product':math.prod(CODES[i]['distance']for i in seq),'n':n,'k':k,'tiles':tiles,'capacity':cap,'unused_capacity':cap-N,'physical_data':n*tiles,'syndrome_ancilla':(n-k)*tiles,'physical_total':phys,'per_lane_upper_scaled':q,'target_joint_scaled':2*N*q,'capacity_joint_scaled':2*cap*q,'naive_extraction_CX_13_rounds':cx*tiles*13,'max_check_weight':maxcheck}

def main():
 t0=time.perf_counter_ns();p0=(1-Fraction(998,1000)**14)/2;p=ceilfrac(p0)
 counts=[];feasible=[];all_hash=hashlib.sha256();target_scaled=TARGET*S;assert target_scaled.denominator==1;target_scaled=int(target_scaled)
 def visit(seq,q,n,k,cx,xsum,zsum,xmax,zmax,maxcheck):
  depth=len(seq)
  if depth:
   row=cost(seq,q,n,k,cx,xsum,zsum,xmax,zmax,maxcheck)
   c=counts[depth-1];c['evaluated']+=1
   all_hash.update(canonical([row['sequence'],row['physical_total'],row['target_joint_scaled'],row['capacity_joint_scaled']])+b'\n')
   if row['target_joint_scaled']<=target_scaled:
    c['target_admitted']+=1
    if row['capacity_joint_scaled']<=target_scaled:c['capacity_admitted']+=1;feasible.append(row)
   if depth==6:return
  for i,a in enumerate(CODES):
   qq=tail(q,a['n'],a['t']);nn=n*a['n'];kk=k*a['k'];cc=a['n']*cx+a['H_weight_sum']*(xsum+zsum);mm=max(maxcheck,a['H_weight_max']*max(xmax,zmax))
   visit(seq+(i,),qq,nn,kk,cc,xsum*a['logical_X_weight_sum'],zsum*a['logical_Z_weight_sum'],xmax*a['logical_X_weight_max'],zmax*a['logical_Z_weight_max'],mm)
 for l in range(1,7):counts.append({'length':l,'evaluated':0,'target_admitted':0,'capacity_admitted':0})
 visit((),p,1,1,0,1,1,1,1,0)
 assert sum(a['evaluated']for a in counts)==sum(7**i for i in range(1,7))
 ordered=sorted(feasible,key=lambda r:(r['physical_total'],r['target_joint_scaled'],r['naive_extraction_CX_13_rounds'],r['sequence']))
 best=ordered[0];front=[];qmin=None
 for r in ordered:
  q=r['target_joint_scaled']
  if qmin is None or q<qmin:front.append(r);qmin=q
 rec={'passed':True,'parent_receipt_sha256':sha(R1/'rate-bound-receipt.json'),'fixed_duration_endpoint':True,'target_joint_upper':rat(TARGET),'logical_target':N,'search_scale':S,'effective_terminal_error_exact':rat(p0),'sequence_lengths':[1,2,3,4,5,6],'code_tags':list(TAGS),'counts':counts,'evaluated_orderings':sum(a['evaluated']for a in counts),'all_ordering_exact_digest':all_hash.hexdigest(),'actual_transition_cache':{'hits':tail.cache_info().hits,'misses':tail.cache_info().misses,'entries':tail.cache_info().currsize},'best_minimum_certified_whole_tile_physical':best,'pareto_physical_vs_joint':front,'top_20_physical':ordered[:20],'elapsed_ns':time.perf_counter_ns()-t0,'scope':'exhaustive all length<=6 ordered sequences over seven previously certified component codes; exact outward-rounded binomial tails at 10^40 scale; target AND padded-capacity joint bound required; lowest whole-tile data+all syndrome ancilla physical among certified homogeneous profiles, no general code optimality or mixture claim'}
 (OUT/'search-receipt.json').write_bytes(canonical(rec));print(json.dumps({k:v for k,v in rec.items()if k not in ('top_20_physical','pareto_physical_vs_joint')},indent=2),flush=True)
if __name__=='__main__':main()
