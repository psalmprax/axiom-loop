"""Finite product-ring coordinate-cover partial descent, exact binary arithmetic.
Candidate sitewise graph transport vs independent full-variable packed F2 linear oracle.
"""
from pathlib import Path
from functools import lru_cache
from itertools import combinations
from collections import Counter,deque
from concurrent.futures import ProcessPoolExecutor,as_completed
import gzip,hashlib,json,random,time,os,argparse
R=Path(__file__).parent
SEED=320000479999061

# Packed row-major binary matrix, integer code; r rows, c column bits.
def row(A,i,c):return (A>>(i*c))&((1<<c)-1)
def ident(n):return sum(1<<(i*n+i)for i in range(n))
@lru_cache(maxsize=200000)
def mul(r,k,c,A,B):
 out=0
 for i in range(r):
  u=row(A,i,k);v=0
  while u:
   bit=u&-u;u^=bit;v^=row(B,bit.bit_length()-1,c)
  out|=v<<(i*c)
 return out

def rank_rows(rows):
 # Candidate row-space elimination (highest pivot), exact binary.
 piv={}
 for x in rows:
  while x:
   j=x.bit_length()-1
   if j in piv:x^=piv[j]
   else:piv[j]=x;break
 return len(piv)

# Exact inverse catalog from candidate row operations.
GL={};INV={}
for n in range(4):
 I=ident(n);g=[];d={}
 for A in range(1<<(n*n)):
  if rank_rows(row(A,i,n)for i in range(n))==n:
   g.append(A)
 for A in g:
  B=next(B for B in g if mul(n,n,n,A,B)==I);d[A]=B
 GL[n]=tuple(g);INV[n]=d

# Independent oracle applies matrices by parity of literal rows, not candidate multiplication.
def apply(A,r,c,x):return sum(((row(A,i,c)&x).bit_count()&1)<<i for i in range(r))
@lru_cache(maxsize=200000)
def direct_images(r,c,A):return tuple(apply(A,r,c,x)for x in range(1<<c))
ORACLE_GL={n:sum(len(set(direct_images(n,n,A)))==1<<n for A in range(1<<(n*n)))for n in range(4)}
assert all(ORACLE_GL[n]==len(GL[n])for n in range(4))

def rref_null(rows,n):
 # Independent direct constraint elimination: leftmost pivot, clear across every row.
 a=[x for x in rows if x];piv=[];k=0
 for j in range(n):
  i=next((i for i in range(k,len(a))if a[i]>>j&1),None)
  if i is None:continue
  a[i],a[k]=a[k],a[i]
  for i in range(len(a)):
   if i!=k and a[i]>>j&1:a[i]^=a[k]
  piv.append(j);k+=1
  if k==len(a):break
 free=[j for j in range(n)if j not in piv];out=[]
 for j in free:
  x=1<<j
  for i,b in enumerate(piv):
   if a[i]>>j&1:x|=1<<b
  out.append(x)
 return out

def o_rank(vectors,n):return n-len(rref_null(vectors,n))

def site_candidate(site):
 ranks,E=site;V=[i for i,r in enumerate(ranks)if r>=0];pair_count=len(V)*(len(V)-1)//2;M={};rankok=True;invert=True;reverse=True
 for u,v,A,B in E:
  r,s=ranks[u],ranks[v];assert u<v and r>=0 and s>=0 and (u,v)not in M
  assert 0<=A<1<<(r*s)and 0<=B<1<<(r*s);M[u,v]=A;M[v,u]=B
  if r!=s:rankok=False;invert=False;reverse=False;continue
  if A not in INV[r]or B not in INV[r]:invert=False
  if mul(r,r,r,A,B)!=ident(r)or mul(r,r,r,B,A)!=ident(r):reverse=False
 triangle=True;tested=0
 for u,v,w in combinations(V,3):
  if (u,v)in M and(v,w)in M and(u,w)in M:
   tested+=1;a,b,c=ranks[u],ranks[v],ranks[w]
   if mul(c,b,a,M[v,w],M[u,v])!=M[u,w]:triangle=False
 valid=rankok and invert and reverse and triangle
 out={'covered':bool(V),'complete':len(E)==pair_count,'rank_match':rankok,'invertible':invert,'inverse':reverse,'triangles':triangle,'checked_triangles':tested,'valid_local':valid}
 if not valid:return out
 if not V:return {**out,'components':0,'raw_rank':0,'projection_ranks':[],'full_raw_effective':True,'completion_exists':True,'completion_count':1,'all_components_coherent':True}
 adj={v:[]for v in V}
 for u,v,A,B in E:adj[u].append(v);adj[v].append(u)
 seen=set();component_ranks=[];projs={};coherent=True
 for root in V:
  if root in seen:continue
  n=ranks[root];I=ident(n);P={root:I};todo=deque([root]);seen.add(root);tree=set()
  while todo:
   u=todo.popleft()
   for v in adj[u]:
    if v in seen:continue
    seen.add(v);tree.add(tuple(sorted((u,v))));P[v]=mul(n,n,n,M[u,v],P[u]);todo.append(v)
  rows=[]
  for u,v,A,B in E:
   if u not in P or(u,v)in tree:continue
   H=mul(n,n,n,INV[n][P[v]],mul(n,n,n,A,P[u]));D=H^I;rows.extend(row(D,j,n)for j in range(n))
  d=n-rank_rows(rows);component_ranks.append(n);coherent &= d==n
  for v in P:projs[v]=d
 raw=sum(projs[v]for v in []);# global compatibility dimension = one fixed space per component
 # Summing component projection dimensions separately, not counting vertices twice.
 visited=set();raw=0
 for v in V:
  if v in visited:continue
  q=[v];visited.add(v)
  for u in q:
   for w in adj[u]:
    if w not in visited:visited.add(w);q.append(w)
  raw+=projs[v]
 effective=all(projs[v]==ranks[v]==raw for v in V)
 exists=coherent and len(set(component_ranks))<=1
 r=component_ranks[0];gcount=1
 for i in range(r):gcount*=((1<<r)-(1<<i))
 count=gcount**(len(component_ranks)-1) if exists else 0
 return {**out,'components':len(component_ranks),'raw_rank':raw,'projection_ranks':[projs[v]for v in V],'full_raw_effective':effective,'completion_exists':exists,'completion_count':count,'all_components_coherent':coherent}

def site_oracle(site):
 ranks,E=site;V=[i for i,r in enumerate(ranks)if r>=0];pair_count=len(V)*(len(V)-1)//2;M={};rankok=True;invert=True;reverse=True;dim=0;offset={};parents={v:v for v in V}
 for v in V:offset[v]=dim;dim+=ranks[v]
 def find(v):
  while parents[v]!=v:v=parents[v]
  return v
 eq=[]
 for u,v,A,B in E:
  r,s=ranks[u],ranks[v];M[u,v]=direct_images(s,r,A);M[v,u]=direct_images(r,s,B)
  rankok &= r==s
  invert &= r==s and len(set(M[u,v]))==1<<r and len(set(M[v,u]))==1<<s
  reverse &= all(M[v,u][z]==x for x,z in enumerate(M[u,v])) and all(M[u,v][z]==x for x,z in enumerate(M[v,u]))
  # Independent direct variable equation rows, including both supplied directions.
  for i in range(s):eq.append((1<<(offset[v]+i))^(row(A,i,r)<<offset[u]))
  for i in range(r):eq.append((1<<(offset[u]+i))^(row(B,i,s)<<offset[v]))
  parents[find(u)]=find(v)
 triangle=True;tested=0
 for u,v,w in combinations(V,3):
  if (u,v)in M and(v,w)in M and(u,w)in M:
   tested+=1;triangle &= all(M[v,w][z]==M[u,w][x]for x,z in enumerate(M[u,v]))
 # Direct oracle classifies rectangular isomorphism as invalid even if empty maps mutually compose.
 reverse=bool(reverse and rankok);invert=bool(invert and rankok);valid=bool(rankok and invert and reverse and triangle)
 out={'covered':bool(V),'complete':len(E)==pair_count,'rank_match':bool(rankok),'invertible':invert,'inverse':reverse,'triangles':bool(triangle),'checked_triangles':tested,'valid_local':valid}
 if not valid:return out
 null=rref_null(eq,dim);raw=len(null);proj={v:o_rank([(x>>offset[v])&((1<<ranks[v])-1)for x in null],ranks[v])for v in V};effective=all(proj[v]==ranks[v]==raw for v in V)
 C={}
 for v in V:C.setdefault(find(v),[]).append(v)
 coherent=True;allr=[]
 for vs in C.values():
  # Project entire nullspace onto each connected component; no path/holonomy algorithm.
  mask=sum(((1<<ranks[v])-1)<<offset[v]for v in vs)
  d=o_rank([x&mask for x in null],dim);coherent &= all(proj[v]==ranks[v]==d for v in vs);allr.append(ranks[vs[0]])
 exists=coherent and len(set(allr))<=1
 count=(ORACLE_GL[allr[0]]**(len(allr)-1) if allr else 1) if exists else 0
 return {**out,'components':len(C),'raw_rank':raw,'projection_ranks':[proj[v]for v in V],'full_raw_effective':effective,'completion_exists':bool(exists),'completion_count':count,'all_components_coherent':bool(coherent)}

def check_sites(sites):
 a=[site_candidate(s)for s in sites];b=[site_oracle(s)for s in sites];assert a==b,(a,b,sites)
 covered=all(x['covered']for x in a);local=all(x['valid_local']for x in a);complete=all(x['complete']for x in a)
 out={'full_coordinate_cover':covered,'all_local_valid':local,'all_overlaps_supplied':complete,'actual_cech_descent_datum':covered and local and complete,'site_metrics':a}
 if local:
  out.update(raw_equalizer_total_F2_dimension=sum(x['raw_rank']for x in a),raw_effective_all_charts=all(x['full_raw_effective']for x in a),full_unique_global_descent=covered and all(x['full_raw_effective']for x in a),complete_on_covered_points=all(x['completion_exists']for x in a),missing_transition_completion_count_on_covered_points=prod(x['completion_count']for x in a),uncovered_points=sum(not x['covered']for x in a))
  if out['actual_cech_descent_datum']:assert out['full_unique_global_descent']and out['missing_transition_completion_count_on_covered_points']==1
 return out

def prod(xs):
 z=1
 for x in xs:z*=x
 return z

def make_site(C,V,r,rng,edges=None,gauges=None):
 ranks=[r if v in V else -1 for v in range(C)];G={v:rng.choice(GL[r])for v in V}if gauges is None else gauges
 pairs=list(combinations(sorted(V),2))if edges is None else sorted(edges);E=[]
 for u,v in pairs:
  A=mul(r,r,r,G[v],INV[r][G[u]]);E.append([u,v,A,INV[r][A]])
 return [ranks,E],G

def random_sites(C,P,rng):
 S=[]
 for _ in range(P):
  V=sorted(rng.sample(range(C),rng.randrange(1,C+1)));r=rng.randrange(4);S.append(make_site(C,V,r,rng)[0])
 # Ensure actual chart cover maps include every declared chart somewhere.
 covered={i for s in S for i,r in enumerate(s[0])if r>=0}
 for v in sorted(set(range(C))-covered):
  S.append(make_site(C,[v],rng.randrange(4),rng)[0])
 return S

def transvection(n):return ident(n)^(1<<1)

def targeted_site(C,typ,rng,j):
 n=2+j%2
 if typ=='full_cover':V=sorted(rng.sample(range(C),rng.randrange(2,C+1)));return make_site(C,V,rng.randrange(4),rng)[0]
 if typ=='connected_partial':
  V=sorted(rng.sample(range(C),rng.randrange(3,C+1)));edges=[tuple(sorted((v,rng.choice(V[:i]))))for i,v in enumerate(V[1:],1)];return make_site(C,V,n,rng,edges)[0]
 if typ in ('disconnected_equal','disconnected_rank_mismatch'):
  V=sorted(rng.sample(range(C),rng.randrange(2,C+1)));k=rng.randrange(1,len(V));a,b=V[:k],V[k:];r1=(1+j%3)if typ=='disconnected_equal'else 1+j%2;r2=r1 if typ=='disconnected_equal'else r1+1
  A,_=make_site(C,a,r1,rng);B,_=make_site(C,b,r2,rng);ranks=[x if x>=0 else y for x,y in zip(A[0],B[0])];return [ranks,sorted(A[1]+B[1])]
 if typ=='hole_cycle':
  V=sorted(rng.sample(range(C),4+(C>=5 and j%2==0)));u,v,w,x=V[:4];edges=[(u,v),(v,w),(w,x),(u,x)]
  if len(V)>4:edges.extend([(u,V[4]),(v,V[4])]) # actual attached triangle, left square hole
  s,G=make_site(C,V,n,rng,edges);J=transvection(n)
  # P_v H P_u^-1 on one hole edge; attached triangle untouched.
  for e in s[1]:
   if e[:2]==[u,x]:e[2]=mul(n,n,n,G[x],mul(n,n,n,J,INV[n][G[u]]));e[3]=INV[n][e[2]];break
  return s
 if typ in('triangle_defect','reverse_defect','singular_map'):
  V=sorted(rng.sample(range(C),rng.randrange(3,C+1)));s,_=make_site(C,V,n,rng);e=s[1][rng.randrange(len(s[1]))];J=transvection(n)
  if typ=='triangle_defect':e[2]=mul(n,n,n,J,e[2]);e[3]=INV[n][e[2]]
  elif typ=='reverse_defect':e[3]=mul(n,n,n,J,e[3])
  else:e[2]&=~((1<<n)-1) # zero first row; singular
  return s
 if typ=='uncovered':return [[-1]*C,[]]
 raise ValueError(typ)

def base_case(j,typ,rng):
 C=4+(j%3);P=3+(j//3)%3;sites=random_sites(C,P,rng);sites.insert(rng.randrange(len(sites)+1),targeted_site(C,typ,rng,j));c=check_sites(sites)
 # Actual family expectations: no mere nonce and no accidental invalid controls.
 if typ=='full_cover':assert c['actual_cech_descent_datum']and c['full_unique_global_descent'];status='pass'
 elif typ=='connected_partial':assert c['all_local_valid']and c['full_coordinate_cover']and not c['all_overlaps_supplied']and c['full_unique_global_descent']and c['missing_transition_completion_count_on_covered_points']==1;status='pass'
 elif typ=='disconnected_equal':assert c['all_local_valid']and not c['raw_effective_all_charts']and c['complete_on_covered_points']and c['missing_transition_completion_count_on_covered_points']>0;status='counterexample'
 elif typ=='disconnected_rank_mismatch':assert c['all_local_valid']and not c['raw_effective_all_charts']and not c['complete_on_covered_points'];status='counterexample'
 elif typ=='hole_cycle':assert c['all_local_valid']and not c['raw_effective_all_charts']and not c['complete_on_covered_points'];status='counterexample'
 elif typ=='uncovered':assert c['all_local_valid']and not c['full_coordinate_cover']and c['raw_effective_all_charts']and not c['full_unique_global_descent'];status='counterexample'
 elif typ=='triangle_defect':assert not c['all_local_valid']and any(x['invertible']and x['inverse']and not x['triangles']for x in c['site_metrics']);status='refused'
 elif typ=='reverse_defect':assert not c['all_local_valid']and any(x['invertible']and not x['inverse']for x in c['site_metrics']);status='refused'
 else:assert not c['all_local_valid']and any(not x['invertible']for x in c['site_metrics']);status='refused'
 return {'input':{'p':2,'charts':C,'sites':sites},'family':typ,'status':status,'metrics':c,'independent_direct_oracle_agrees':True}

def morph_site(C,V,r,s,rng):
 A,P=make_site(C,V,r,rng);B,Q=make_site(C,V,s,rng);H=rng.randrange(1<<(r*s));maps=[]
 for v in V:maps.append([v,mul(s,s,r,Q[v],mul(s,r,r,H,INV[r][P[v]]))])
 return [A,B,maps]

def morph_check(site):
 A,B,Maps=site;ar,ae=A;br,be=B;ca,cb=site_candidate(A),site_candidate(B);oa,ob=site_oracle(A),site_oracle(B);assert ca==oa and cb==ob and ca['valid_local']and cb['valid_local']and ca['full_raw_effective']and cb['full_raw_effective'];V=[i for i,x in enumerate(ar)if x>=0];assert V==[i for i,x in enumerate(br)if x>=0];r,s=ar[V[0]],br[V[0]];M=dict(Maps);assert set(M)==set(V)
 Bs={(u,v):(X,Y)for u,v,X,Y in be};candidate=True;oracle=True;offset={v:i*r*s for i,v in enumerate(V)};dim=len(V)*r*s;eq=[]
 for u,v,A0,A1 in ae:
  B0,B1=Bs[u,v]
  candidate &= mul(s,r,r,M[v],A0)==mul(s,s,r,B0,M[u])and mul(s,r,r,M[u],A1)==mul(s,s,r,B1,M[v])
  for AA,BB,a,b in[(A0,B0,u,v),(A1,B1,v,u)]:
   # Direct vector-space oracle: apply both compositions to every source basis vector.
   for j in range(r):oracle &= apply(M[b],s,r,apply(AA,r,r,1<<j))==apply(BB,s,s,apply(M[a],s,r,1<<j))
   # One F2 equation for each output matrix coefficient of M_b AA = BB M_a.
   for i in range(s):
    for j in range(r):
     z=0
     for k in range(r):
      if AA>>(k*r+j)&1:z^=1<<(offset[b]+i*r+k)
     for k in range(s):
      if BB>>(i*s+k)&1:z^=1<<(offset[a]+k*r+j)
     eq.append(z)
 direct_dim=len(rref_null(eq,dim));expected=r*s;assert bool(candidate)==bool(oracle)and direct_dim==expected
 return {'compatible':bool(candidate),'Hom_F2_dimension':expected,'direct_Hom_F2_dimension':direct_dim}

def morph_case(j,valid,rng):
 C=4+j%3;P=3+(j//3)%3;S=[]
 for _ in range(P):
  V=sorted(rng.sample(range(C),rng.randrange(1,C+1)));r,s=rng.randrange(4),rng.randrange(4);S.append(morph_site(C,V,r,s,rng))
 # Guarantee an actual nontrivial overlap morphism, not a perturbation on isolated sites.
 V=sorted(rng.sample(range(C),rng.randrange(2,C+1)));r,s=1+rng.randrange(3),1+rng.randrange(3);T=morph_site(C,V,r,s,rng)
 if not valid:T[2][rng.randrange(len(V))][1]^=1<<(rng.randrange(r*s))
 S.insert(rng.randrange(len(S)+1),T);res=[morph_check(x)for x in S];assert all(x['compatible']for x in res)==valid
 return {'input':{'p':2,'charts':C,'morphism_sites':S},'family':'valid_morphism'if valid else'invalid_morphism','status':'pass'if valid else'refused','metrics':{'all_compatible':valid,'Hom_F2_dimension':sum(x['Hom_F2_dimension']for x in res),'direct_Hom_F2_dimension':sum(x['direct_Hom_F2_dimension']for x in res),'site_metrics':res},'independent_direct_oracle_agrees':True}

FAMILIES=[('full_cover',20000),('connected_partial',20000),('disconnected_equal',15000),('disconnected_rank_mismatch',15000),('hole_cycle',20000),('triangle_defect',15000),('reverse_defect',10000),('singular_map',10000),('uncovered',10000),('valid_morphism',10000),('invalid_morphism',15000)]
assert sum(c for _,c in FAMILIES)==160000

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).digest()

def worker(task):
 family,count,start,idx=task;rng=random.Random(SEED+idx*1000003);seen=set();statuses=Counter();stats=Counter();p=R/f'part-{idx:02d}.jsonl.gz';t=time.monotonic()
 with gzip.open(p,'wt',compresslevel=1,encoding='utf-8')as fp,(R/f'part-{idx:02d}.hashes').open('wb')as hf:
  for j in range(count):
   for _ in range(30):
    c=morph_case(j,family=='valid_morphism',rng)if family.endswith('morphism')else base_case(j,family,rng);h=digest(c['input'])
    if h not in seen:seen.add(h);break
   else:raise RuntimeError('semantic duplicate generation')
   c['id']=start+j;statuses[c['status']]+=1;z=c['metrics'];stats['valid_local']+=bool(z.get('all_local_valid'));stats['actual_full_cech']+=bool(z.get('actual_cech_descent_datum'));stats['raw_effective']+=bool(z.get('raw_effective_all_charts'));stats['global_effective']+=bool(z.get('full_unique_global_descent'));stats['completable']+=bool(z.get('complete_on_covered_points'));stats['unique_completion']+=z.get('missing_transition_completion_count_on_covered_points')==1;stats['morphism_compatible']+=bool(z.get('all_compatible'));stats['morphism_cases']+=family.endswith('morphism')
   fp.write(json.dumps(c,separators=(',',':'))+'\n');hf.write(h)
   if (j+1)%5000==0:print(family,j+1,'elapsed',round(time.monotonic()-t,1),flush=True)
 out={'family':family,'count':count,'start':start,'end':start+count-1,'status':dict(statuses),'stats':dict(stats),'seconds':time.monotonic()-t};(R/f'part-{idx:02d}.summary.json').write_text(json.dumps(out,indent=2)+'\n');print('done',out,flush=True);return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=3);args=ap.parse_args();tasks=[];i=320000
 for idx,(family,count)in enumerate(FAMILIES):tasks.append((family,count,i,idx));i+=count
 assert i==480000;t=time.monotonic();parts=[]
 with ProcessPoolExecutor(max_workers=args.workers)as ex:
  fs=[ex.submit(worker,task)for task in tasks]
  for f in as_completed(fs):parts.append(f.result())
 # Check genuine uniqueness across all families independent of family labels and identifiers.
 seen=set()
 for _,count,_,idx in tasks:
  b=(R/f'part-{idx:02d}.hashes').read_bytes();assert len(b)==32*count
  for j in range(0,len(b),32):h=b[j:j+32];assert h not in seen,'cross-family duplicate';seen.add(h)
 assert len(seen)==160000
 with (R/'cases.jsonl.gz').open('wb')as out:
  for _,_,_,idx in tasks:out.write((R/f'part-{idx:02d}.jsonl.gz').read_bytes())
 # Gzip concatenated members are standard; validate every record id in final file.
 st=Counter();n=0
 with gzip.open(R/'cases.jsonl.gz','rt',encoding='utf-8')as fp:
  for line in fp:
   c=json.loads(line);assert c['id']==320000+n and c['independent_direct_oracle_agrees'];n+=1;st[c['status']]+=1
 assert n==160000 and not st['failed']
 out={'ids':[320000,479999],'cases':160000,'distinct_semantic_inputs':len(seen),'families':dict(FAMILIES),'status':dict(st),'parts':sorted(parts,key=lambda z:z['start']),'seconds':time.monotonic()-t,'scope':'finite product ring coordinate cover and partial comparison/equalizer; actual full cover Cech condition vs missing overlap and cycle defects; exact independent direct F2 linear oracle; no absolute shtuka claim'}
 (R/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
if __name__=='__main__':main()
