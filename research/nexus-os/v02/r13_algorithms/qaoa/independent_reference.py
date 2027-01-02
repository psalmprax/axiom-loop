#!/usr/bin/env python3
"""Independent full dense matrix QAOA oracle; native probabilities and all grid optima."""
import argparse, cmath, itertools, json, math, random, subprocess, hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--host',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
host=a.host.resolve();calls=0
def native(*args):
 global calls
 calls+=1
 r=subprocess.run([host,*map(str,args)],capture_output=True,text=True,check=True)
 tag,*values=r.stdout.split();return tag,[float(x) for x in values] if tag=='P' else [int(x) for x in values]
# Oracle uses matrix elements of the full Kronecker product, not native in-place pairs.
def oracle_precompute(n):
 N=2**n
 weights=[[(x^y).bit_count() for y in range(N)]for x in range(N)]
 matrices=[]
 for beta in range(8):
  c=math.cos(beta*math.pi/8);off=-1j*math.sin(beta*math.pi/8)
  powers=[c**(n-h)*off**h for h in range(n+1)]
  matrices.append([[powers[h] for h in row] for row in weights])
 return matrices
M={n:oracle_precompute(n) for n in range(2,7)}
def curve(n,mask):
 edges=[e for i,e in enumerate(itertools.combinations(range(n),2))if mask>>i&1]
 bits=list(itertools.product([0,1],repeat=n))
 # Oracle tuples reverse so vertex0 tracks bit0, not lexicographic position.
 cost=[sum(x[n-1-i]!=x[n-1-j] for i,j in edges)for x in bits]
 best=-1.;selected=None;allp={}
 for gamma in range(16):
  phase=[cmath.exp(-1j*gamma*math.pi/8*c)/math.sqrt(2**n)for c in cost]
  for beta,matrix in enumerate(M[n]):
   prob=[abs(sum(u*v for u,v in zip(row,phase)))**2 for row in matrix]
   expect=sum(c*x for c,x in zip(cost,prob));assert abs(sum(prob)-1)<1e-12
   allp[gamma,beta]=(prob,expect)
   if expect>best+1e-12:best=expect;selected=(gamma,beta)
 return cost,edges,best,selected,allp
rng=random.Random(20270113)
graphs=[(2,1),(3,7),(4,63),(4,33),(5,1023),(6,32767)]
for n in range(2,7):
 masks=list(range(1,2**(n*(n-1)//2)));rng.shuffle(masks)
 graphs.extend((n,m) for m in masks[:12] if (n,m) not in graphs)
max_prob_err=max_field_err=0;number_probs=0;grid_points=0;best_pts=0;improved=0;max_ratio=0.;min_ratio=1.;outcomes=[]
for graph_id,(n,mask) in enumerate(graphs):
 cost,edges,best,(gamma,beta),allp=curve(n,mask);k=len(edges);opt=max(cost);P,_=allp[gamma,beta]
 success=sum(p for p,c in zip(P,cost)if c==opt);probable=next(x for x,p in enumerate(P)if max(P)-p<1e-12)
 tag,r=native(n,mask);assert tag=='R' and len(r)==12
 exact_fields=[n,k,gamma,beta,None,opt,None,None,None,probable,None,None]
 for i,x in enumerate(exact_fields):
  if x is not None:assert r[i]==x,(n,mask,i,r[i],x)
 vals={4:best,6:success,7:best/opt,8:k/2,10:P[probable],11:1}
 for i,x in vals.items():
  err=abs(r[i]-round(x*1e9));assert err<=1,(n,mask,i,r[i],x);max_field_err=max(max_field_err,err)
 best_pts+=1;ratio=best/opt;min_ratio=min(min_ratio,ratio);max_ratio=max(max_ratio,ratio)
 if best>k/2+1e-12:improved+=1
 # Full probability grid on six representative graphs, plus selected point and
 # two fixed-seed fresh angles on every holdout.
 points=list(allp) if graph_id<6 else [(gamma,beta),(rng.randrange(16),rng.randrange(8)),(rng.randrange(16),rng.randrange(8))]
 for g,b in points:
  tag,prob=native(n,mask,g,b);assert tag=='P' and len(prob)==2**n
  expected,_=allp[g,b];err=max(abs(x-y)for x,y in zip(prob,expected));assert err<1e-12
  max_prob_err=max(max_prob_err,err);number_probs+=len(prob);grid_points+=1
 outcomes.append({'n':n,'mask':mask,'edge_count':k,'grid_expectation':best,'maxcut':opt,'ratio':ratio,'uniform':k/2})
neg=[[],[1,1],[7,1],[3,0],[3,8],[6,32768],[2,2],[3,7,0],[3,7,16,0],[3,7,0,8]]
for args in neg:assert native(*args)==('ERR',[1]),args
res={'status':'pass','scope':'p=1 complement and angle orbit quotient, dense independent fixed grid oracle, no hardware or general advantage','source_sha256':hashlib.sha256(Path(__file__).with_name('algorithm.rs').read_bytes()).hexdigest(),'graphs':len(graphs),'grid_objective_points_oracle':len(graphs)*128,'selected_grid_optima_matched':best_pts,'native_probability_grid_points':grid_points,'native_probability_values':number_probs,'max_probability_abs_error':max_prob_err,'max_fixed_field_integer_error':max_field_err,'negative_controls':len(neg),'graphs_expectation_above_uniform':improved,'minimum_approximation_ratio':min_ratio,'maximum_approximation_ratio':max_ratio,'native_processes':calls,'outcomes':outcomes}
a.out.write_text(json.dumps(res,indent=2)+'\n');print(json.dumps({k:v for k,v in res.items()if k!='outcomes'}))
