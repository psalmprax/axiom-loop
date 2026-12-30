"""Relation-kernel coherence for finite group semilinear actions, plus exact effective-descent obstruction.
Independent oracle expands finite-field semilinearity into prime-field matrices and tests the whole group table.
"""
from pathlib import Path
from collections import Counter,deque
from functools import lru_cache
from itertools import product,permutations
from math import gcd
import json,random,hashlib,time
import numpy as np
from field_prior import getfield,eye,mm,tw,inv,randomGL,compose,power,gauge,fromgauge,lin,rank
R=Path(__file__).parent
SEED=32004799061

class Group:
 def __init__(self,name):
  self.name=name
  if name.startswith('Cp2-'):
   p=int(name.split('-')[-1]);self.p=p;self.elements=list(product(range(p),repeat=2));self.e=(0,0);self.generators=[(1,0),(0,1)]
   self.mul=lambda g,h:tuple((x+y)%p for x,y in zip(g,h))
  elif name=='S3':
   self.elements=list(permutations(range(3)));self.e=(0,1,2);self.generators=[(1,0,2),(0,2,1)]
   self.mul=lambda g,h:tuple(g[h[i]]for i in range(3))
  elif name=='D8':
   self.elements=list(product(range(4),range(2)));self.e=(0,0);self.generators=[(1,0),(0,1)]
   self.mul=lambda g,h:((g[0]+(-1)**g[1]*h[0])%4,(g[1]+h[1])%2)
  else:raise ValueError(name)
  self.n=len(self.elements);self.index={g:i for i,g in enumerate(self.elements)}
  assert all(self.mul(self.mul(g,h),j)==self.mul(g,self.mul(h,j))for g,h,j in product(self.elements,repeat=3))
  # Independent canonical group word map: abstract table only, left multiplication, first two generators.
  self.words={self.e:()};todo=deque([self.e])
  while todo:
   g=todo.popleft()
   for j,s in enumerate(self.generators):
    z=self.mul(s,g)
    if z not in self.words:self.words[z]=(j,)+self.words[g];todo.append(z)
  assert len(self.words)==self.n
 def order(self,g):
  x=self.e
  for k in range(1,self.n+1):
   x=self.mul(x,g)
   if x==self.e:return k
  raise AssertionError('order')
 def subgroup(self,g):
  x=self.e;out={x:0}
  for k in range(1,self.order(g)):x=self.mul(x,g);out[x]=k
  return out
 def character(self,m,variant):
  if self.name.startswith('Cp2-'):
   p=self.p
   if m%p:return {g:0 for g in self.elements}
   # including proper image in a larger finite field extension
   c=(m//p);a,b=((1,0),(0,1),(1,1))[variant%3]
   out={g:c*((a*g[0]+b*g[1])%p)%m for g in self.elements}
  elif self.name=='S3':
   c=m//2 if m%2==0 else 0;out={g:c*(sum(g[i]>g[j]for i in range(3)for j in range(i+1,3))%2)%m for g in self.elements}
  else:
   c=m//2 if m%2==0 else 0;out={g:c*((g[1]+(variant%2)*g[0])%2)%m for g in self.elements}
  assert all(out[self.mul(g,h)]==(out[g]+out[h])%m for g,h in product(self.elements,repeat=2))
  return out

@lru_cache(None)
def getgroup(name):return Group(name)
def transvections(n):
 A,B=eye(n),eye(n);A[0][1]=1;B[0][2]=1;return A,B

def perm_matrix(g,n):
 out=[[0]*n for _ in range(n)]
 for i,j in enumerate(g):out[j][i]=1
 return out
def block_perm(g,n):
 P=eye(n)
 for i in range(len(g)):
  for j in range(len(g)):P[i][j]=int(g[j]==i)
 return P

def base_rep(F,G,n,mode):
 # Constant representation on prime-field coefficients. Factor mode trivial on whole group.
 if mode=='factor':return {g:eye(n)for g in G.elements}
 if G.name.startswith('Cp2-'):
  assert F.p==G.p and n>=3;A,B=transvections(n)
  return {g:mm(F,power(F,(A,0),g[0])[0],power(F,(B,0),g[1])[0])for g in G.elements}
 if G.name=='S3':return {g:block_perm(g,n)for g in G.elements}
 return {g:block_perm(tuple((g[0]+(-1)**g[1]*i)%4 for i in range(4)),n)for g in G.elements}

def gauge_maps(F,G,gens,chi,R0,P):return [gauge(F,R0[g],chi[g],P)for g in gens]

def power_pair(F,g,n):return power(F,g,n)
def local_diagnostics(F,G,gens,chi,As):
 n=len(As[0]);I=(eye(n),0);S=[(A,chi[g])for g,A in zip(gens,As)];invert=all(inv(F,A)is not None for A in As)
 local=[power_pair(F,s,G.order(g))==I for s,g in zip(S,gens)]
 commute_flags=[];overlaps=[]
 for i in range(len(gens)):
  for j in range(i):
   u,v=gens[i],gens[j]
   if G.mul(u,v)==G.mul(v,u):commute_flags.append(compose(F,S[i],S[j])==compose(F,S[j],S[i]))
   a,b=G.subgroup(u),G.subgroup(v)
   overlaps.append(all(power_pair(F,S[i],a[x])==power_pair(F,S[j],b[x])for x in a.keys()&b.keys()))
 return {'invertible':invert,'all_orders':all(local),'individual_orders':local,'commuting_when_required':all(commute_flags),'all_pairwise_overlaps':all(overlaps)}

def criterion(F,G,gens,chi,As):
 n=len(As[0]);diagnostics=local_diagnostics(F,G,gens,chi,As);S=[(A,chi[g])for g,A in zip(gens,As)];I=(eye(n),0)
 assigned={G.e:I};todo=deque([G.e]);conflicts=[]
 while todo:
  g=todo.popleft()
  for i,s in enumerate(gens):
   h=G.mul(g,s);T=compose(F,assigned[g],S[i]);assert T[1]==chi[h]
   if h not in assigned:assigned[h]=T;todo.append(h)
   elif assigned[h]!=T:conflicts.append((G.index[g],i,G.index[h]))
 assert len(assigned)==G.n
 valid=diagnostics['invertible']and not conflicts
 # The finite graph criterion itself implies norms, necessary commutation and overlaps.
 if valid:assert diagnostics['all_orders']and diagnostics['commuting_when_required']and diagnostics['all_pairwise_overlaps']
 ker=[g for g in G.elements if chi[g]==0];d=gcd(F.m,*chi.values())
 effective=valid and all(assigned[g]==I for g in ker)
 return {**diagnostics,'valid_action':valid,'relation_edge_conflicts':len(conflicts),'first_conflict':conflicts[0]if conflicts else None,'group_order':G.n,'generator_count':len(gens),'kernel_order':len(ker),'fixed_field_degree':d,'effective_full_descent':effective,'checked_edges':G.n*len(gens)},assigned

def matrix_rank(A,p):return rank(A,p)
def oracle(F,G,gens,chi,As):
 p=F.p;m=F.m;n=len(As[0]);dim=n*m;I=np.eye(dim,dtype=np.int64);S=[lin(F,A,chi[g])for g,A in zip(gens,As)]
 # Canonical word map formed using first two generators only, fixed independent abstract table.
 mats={}
 for g,w in G.words.items():
  M=I.copy()
  for i in w:M=M@S[i]%p
  mats[g]=M
 invertible=all(rank(x,p)==dim for x in S)
 mismatch=[i for i,g in enumerate(gens)if not np.array_equal(mats[g],S[i])]
 relation=[]
 for g,h in product(G.elements,repeat=2):
  if not np.array_equal(mats[g]@mats[h]%p,mats[G.mul(g,h)]):relation.append((G.index[g],G.index[h]))
 valid=invertible and not mismatch and not relation
 # Independently check local orders and all intersections using *actual supplied* matrices.
 pw=[]
 for g,X in zip(gens,S):
  ys=[I]
  for _ in range(G.order(g)):ys.append(ys[-1]@X%p)
  pw.append(ys)
 orders=[np.array_equal(ys[-1],I)for ys in pw];comm=[];overlap=[]
 for i,g in enumerate(gens):
  for j in range(i):
   h=gens[j]
   if G.mul(g,h)==G.mul(h,g):comm.append(np.array_equal(S[i]@S[j]%p,S[j]@S[i]%p))
   a,b=G.subgroup(g),G.subgroup(h);overlap.append(all(np.array_equal(pw[i][a[x]],pw[j][b[x]])for x in a.keys()&b.keys()))
 ker=[g for g in G.elements if chi[g]==0];d=gcd(m,*chi.values());fixed_dim=dim-rank(np.vstack([X-I for X in S])%p,p)
 effective=valid and all(np.array_equal(mats[g],I)for g in ker);ker_dim=None
 if valid:
  ker_prime=dim-rank(np.vstack([mats[g]-I for g in ker])%p,p);assert ker_prime%m==0;ker_dim=ker_prime//m
  assert fixed_dim==d*ker_dim and effective==(ker_dim==n)
 return {'invertible':invertible,'all_orders':all(orders),'individual_orders':[bool(x)for x in orders],'commuting_when_required':all(comm),'all_pairwise_overlaps':all(overlap),'valid_action':valid,'generator_word_mismatches':mismatch,'multiplication_table_conflicts':len(relation),'checked_group_pairs':G.n**2,'first_table_conflict':relation[0]if relation else None,'kernel_order':len(ker),'fixed_field_degree':d,'kernel_invariant_K_dimension':ker_dim,'whole_group_invariant_Fp_dimension':fixed_dim,'effective_full_descent':effective},mats

def check(F,G,gens,chi,As):
 c,act=criterion(F,G,gens,chi,As);o,mats=oracle(F,G,gens,chi,As)
 assert all(c[k]==o[k]for k in ('invertible','all_orders','individual_orders','commuting_when_required','all_pairwise_overlaps','valid_action','effective_full_descent')),(c,o)
 if c['valid_action']:
  # Direct independent matrix expansion of every assigned semilinear action, not just status.
  assert all(np.array_equal(lin(F,A,k),mats[g])for g,(A,k)in act.items())
 return c,o,mats

def data(F,G,gens,chi,As):return {**F.meta(),'group':G.name,'generators':gens,'scalar_character':[(g,chi[g])for g in G.elements],'actions':As}

def parameters(i,typ,r):
 if typ.startswith('abelian')or typ in('triple','overlap'):
  p=2+i%2;G=getgroup('Cp2-'+str(p));m=p*(1+(i//2)%2);n=3+(i//4)%2
  F=getfield(p,m);chi=G.character(m,i//4);gens=list(G.generators)
  gens.append(G.generators[0] if typ=='overlap' else G.mul(*G.generators));return F,G,n,chi,gens
 if typ=='bad_order':
  p=(3,5)[i%2];G=getgroup('S3');m=2+2*((i//2)%2);n=3+(i//4)%2;F=getfield(p,m)
 else:
  G=getgroup(('S3','D8')[i%2]);p=(2,3,5)[(i//2)%3];m=2+2*((i//6)%2);n=(3 if G.name=='S3'else 4)+(i//12)%2;F=getfield(p,m)
 chi=G.character(m,i//12);return F,G,n,chi,list(G.generators)

def gen_case(i,typ,r):
 F,G,n,chi,gens=parameters(i,typ,r);mode='factor' if typ in('abelian_factor','singular','bad_order')or (typ=='nonabelian_valid'and i%4<2) else 'faithful'
 R0=base_rep(F,G,n,mode);P=randomGL(F,n,r);As=gauge_maps(F,G,gens,chi,R0,P)
 if typ=='triple':
  A,B=transvections(n);As=gauge_maps(F,G,gens,chi,{gens[0]:A,gens[1]:B,gens[2]:A},P)
 elif typ=='overlap':
  A,B=transvections(n);As=[gauge(F,X,chi[g],P)for X,g in zip([A,B,B],gens)]
 elif typ=='nonabelian_conflict':
  if G.name=='S3':
   if F.p==2:A,B=transvections(n)
   else:A=eye(n);B=eye(n);A[0][0]=F.neg(1);B[1][1]=F.neg(1)
  else:A=block_perm((1,2,3,0),n);B=eye(n)
  As=[gauge(F,X,chi[g],P)for X,g in zip([A,B],gens)]
 elif typ=='bad_order':
  J=eye(n);J[0][1]=1;As[0]=gauge(F,J,chi[gens[0]],P)
 elif typ=='singular':As[0]=[row[:]for row in As[0]];As[0][i%n]=[0]*n
 c,o,_=check(F,G,gens,chi,As)
 if typ in('abelian_factor','abelian_kernel','nonabelian_valid'):
  assert c['valid_action'];status='pass'
  if mode=='factor':assert c['effective_full_descent']
  else:assert not c['effective_full_descent']
 elif typ=='triple':assert c['invertible']and c['all_orders']and c['commuting_when_required']and c['all_pairwise_overlaps']and not c['valid_action'];status='counterexample'
 elif typ=='overlap':assert c['invertible']and c['all_orders']and c['commuting_when_required']and not c['all_pairwise_overlaps']and not c['valid_action'];status='counterexample'
 elif typ=='nonabelian_conflict':assert c['invertible']and c['all_orders']and c['all_pairwise_overlaps']and not c['valid_action'];status='counterexample'
 elif typ=='bad_order':assert c['invertible']and not c['all_orders']and not c['valid_action'];status='refused'
 else:assert not c['invertible']and not c['valid_action'];status='refused'
 return {'input':{**data(F,G,gens,chi,As),'family':typ},'status':status,'criterion':c,'independent_matrix_oracle':o}

def constraint_rank(F,domain,codomain,keys,r,s):
 # Every K-linear coefficient matrix basis vector expanded via independent field arithmetic.
 cols=[]
 for i in range(s):
  for j in range(r):
   for a in F.basis:
    M=[[0]*r for _ in range(s)];M[i][j]=a;Z=lin(F,M,0)
    cols.append(np.concatenate([(Z@domain[g]-codomain[g]@Z).ravel()for g in keys])%F.p)
 return len(cols)-rank(np.column_stack(cols),F.p)
def morph_case(i,valid,r):
 # Use small nonabelian representations and varying scalar field; same representation, independent gauges.
 G=getgroup(('S3','D8')[i%2]);p=(2,3,5)[(i//2)%3];m=2;F=getfield(p,m);chi=G.character(m,i//6);gens=list(G.generators);n=3 if G.name=='S3'else 4
 mode='factor'if i%4<2 else'faithful';R0=base_rep(F,G,n,mode);P=randomGL(F,n,r);Q=randomGL(F,n,r);A=gauge_maps(F,G,gens,chi,R0,P);B=gauge_maps(F,G,gens,chi,R0,Q)
 c,o,X=check(F,G,gens,chi,A);d,z,Y=check(F,G,gens,chi,B);assert c['valid_action']and d['valid_action']
 H=eye(n)
 # Valid scalar over fixed field, nonzero. Invalid coefficient outside fixed field ensures a mismatch.
 if valid:
  scalar=r.randrange(1,p);H=[[scalar*x for x in row]for row in H]
 else:H[0][0]=F.basis[1]
 M=mm(F,mm(F,Q,H),inv(F,P));v=all(mm(F,M,a)==mm(F,b,tw(F,M,chi[g]))for g,a,b in zip(gens,A,B))
 T=lin(F,M,0);local=all(np.array_equal(T@X[g]%p,Y[g]@T%p)for g in gens);glob=all(np.array_equal(T@X[g]%p,Y[g]@T%p)for g in G.elements)
 assert v==local==glob==valid
 ker=[g for g in G.elements if not chi[g]];dimKp=constraint_rank(F,X,Y,ker,n,n);dimGp=constraint_rank(F,X,Y,gens,n,n);assert dimKp%m==0
 degree=gcd(m,*chi.values());assert dimGp==degree*(dimKp//m)
 return {'input':{**data(F,G,gens,chi,A),'family':'valid_morphism'if valid else'invalid_morphism','codomain_actions':B,'M':M},'status':'pass'if valid else'refused','criterion':{'local_equivariant':v,'domain':c,'codomain':d},'independent_matrix_oracle':{'local_equivariant':local,'global_equivariant':glob,'kernel_Hom_K_dimension':dimKp//m,'group_Hom_Fp_dimension':dimGp,'expected_group_Hom_Fp_dimension':degree*(dimKp//m),'domain':o,'codomain':z}}

def main():
 r=random.Random(SEED);cases=[];seen=set();families=[('abelian_factor',200),('abelian_kernel',200),('nonabelian_valid',200),('triple',200),('overlap',150),('nonabelian_conflict',150),('bad_order',150),('singular',100),('valid_morphism',125),('invalid_morphism',125)];t=time.monotonic();i=3200
 for typ,count in families:
  for j in range(count):
   for _ in range(20):
    c=morph_case(j,typ=='valid_morphism',r)if typ.endswith('morphism')else gen_case(j,typ,r);h=hashlib.sha256(json.dumps({k:v for k,v in c['input'].items()if k!='family'},sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if h not in seen:seen.add(h);break
   else:raise RuntimeError('semantic duplicate generation')
   c['id']=i;i+=1;cases.append(c)
   if i%50==0:print(i-1,typ,'elapsed',round(time.monotonic()-t,2),flush=True)
  (R/'cases.json').write_text(json.dumps(cases,separators=(',',':'))+'\n')
 assert i==4800 and len(cases)==len(seen)==1600
 by=Counter(c['input']['family']for c in cases);sta=Counter(c['status']for c in cases);valid=[c for c in cases if c['criterion'].get('valid_action')];out={'ids':[3200,4799],'cases':1600,'distinct_semantic_inputs':len(seen),'families':dict(by),'status':dict(sta),'valid_group_actions_excluding_morphism_objects':len(valid),'effective_full_descent':sum(c['criterion']['effective_full_descent']for c in valid),'valid_group_actions_not_effective_full_descent':sum(not c['criterion']['effective_full_descent']for c in valid),'seconds':time.monotonic()-t,'scope':'finite group semilinear relation coherence and kernel-trivial effective descent; not a new absolute shtuka construction or finite-field noncyclic Galois action'}
 (R/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
if __name__=='__main__':main()
