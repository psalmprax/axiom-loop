"""Finite multi-chart semilinear graph/groupoid equalizer and effective module gluing.
A spanning-tree/Schreier scalar-kernel algorithm is compared with an independent
full-chart prime-field system. No absolute shtuka or general scheme gluing claim.
"""
from pathlib import Path
from collections import Counter,deque
from functools import lru_cache
from math import gcd
import json,random,hashlib,time
import numpy as np
from field_prior import getfield,eye,mm,tw,inv,randomGL,compose,lin,rank,null_basis
R=Path(__file__).parent
SEED=3200047999061

def inverse(F,T):
 A,k=T;B=inv(F,A);assert B is not None
 return tw(F,B,-k),(-k)%F.m

def chain(F,*Ts):
 x=Ts[0]
 for T in Ts[1:]:x=compose(F,x,T)
 return x

def rankK(F,rows,n):
 A=[list(v)for v in rows];k=0
 for j in range(n):
  p=next((i for i in range(k,len(A))if A[i][j]),None)
  if p is None:continue
  A[k],A[p]=A[p],A[k];v=F.inv(A[k][j]);A[k]=[F.mul(v,x)for x in A[k]]
  for i in range(k+1,len(A)):
   v=A[i][j]
   if v:A[i]=[F.sub(x,F.mul(v,y))for x,y in zip(A[i],A[k])]
  k+=1
  if k==len(A):break
 return k

def kernel_span(F,Hs,n):
 """Only scalar quotient representatives needed, never enumerate full GL holonomy group."""
 I=(eye(n),0);m=F.m;rep={0:I};todo=deque([0])
 while todo:
  a=todo.popleft()
  for H in Hs:
   b=(a+H[1])%m
   if b not in rep:rep[b]=compose(F,rep[a],H);todo.append(b)
 d=gcd(m,*(H[1]for H in Hs));assert len(rep)==m//d
 ips={a:inverse(F,x)for a,x in rep.items()};rows=[];nonidentity=0
 for a,A in rep.items():
  for H in Hs:
   B=chain(F,A,H,ips[(a+H[1])%m]);assert B[1]==0
   if B!=I:
    nonidentity+=1;rows.extend([[F.sub(v,int(i==j))for j,v in enumerate(r)]for i,r in enumerate(B[0])])
 q=n-rankK(F,rows,n);return {'scalar_degree':d,'scalar_quotient_order':len(rep),'kernel_relators':len(rep)*len(Hs),'nonidentity_kernel_relators':nonidentity,'kernel_invariant_K_dimension':q,'global_section_Fp_dimension':d*q,'effective_full_gluing':q==n}

def unipotent(n):A=eye(n);A[0][1]=1;return A

def maps(edges):
 out={}
 for u,v,k,A,l,B in edges:assert (u,v)not in out and (v,u)not in out;out[u,v]=(A,k);out[v,u]=(B,l)
 return out

def local_gate(F,ranks,edges,faces):
 M=maps(edges);invert=True;rev=True;face_bad=[]
 for u,v,k,A,l,B in edges:
  assert ranks[u]==ranks[v]==len(A)==len(B);n=ranks[u];I=(eye(n),0)
  invert &= inv(F,A)is not None and inv(F,B)is not None
  rev &= chain(F,(A,k),(B,l))==I and chain(F,(B,l),(A,k))==I
 for u,v,w in faces:
  if compose(F,M[v,w],M[u,v])!=M[u,w]:face_bad.append((u,v,w))
 return bool(invert),bool(rev),not face_bad,face_bad

def forest(F,ranks,edges):
 M=maps(edges);adj={i:[]for i in range(len(ranks))}
 for u,v,*_ in edges:adj[u].append(v);adj[v].append(u)
 seen=set();out=[]
 for root in range(len(ranks)):
  if root in seen:continue
  P={root:(eye(ranks[root]),0)};todo=deque([root]);seen.add(root);tree=[]
  while todo:
   u=todo.popleft()
   for v in sorted(adj[u]):
    if v in seen:continue
    seen.add(v);tree.append(tuple(sorted((u,v))));P[v]=compose(F,M[u,v],P[u]);todo.append(v)
  invP={v:inverse(F,T)for v,T in P.items()};Hs=[];ids=[]
  for i,(u,v,k,A,l,B)in enumerate(edges):
   if u in P and tuple(sorted((u,v)))not in tree:
    H=chain(F,invP[v],(A,k),P[u]);Hs.append(H);ids.append(i)
  out.append((sorted(P),P,Hs,ids))
 return out

def candidate(F,ranks,edges,faces):
 invert,rev,cocycle,bad=local_gate(F,ranks,edges,faces);ok=invert and rev and cocycle
 o={'invertible':invert,'inverse_compatible':rev,'triangle_cocycles':cocycle,'failed_triangles':bad,'valid_groupoid_data':ok}
 if not ok:return o,None
 components=forest(F,ranks,edges);rs=[]
 for vs,P,Hs,ids in components:rs.append({'vertices':vs,'rank':ranks[vs[0]],'cycle_count':len(Hs),**kernel_span(F,Hs,ranks[vs[0]])})
 o.update(components=rs,global_section_Fp_dimension=sum(x['global_section_Fp_dimension']for x in rs),scalar_equalizer_Fp_dimension=sum(x['scalar_degree']for x in rs),effective_full_gluing=all(x['effective_full_gluing']for x in rs))
 return o,components

def direct_blocks(F,vertices,ranks,edges,scalar=False):
 m=F.m;p=F.p;size={v:m*(1 if scalar else ranks[v])for v in vertices};off={};dim=0
 for v in vertices:off[v]=dim;dim+=size[v]
 blocks=[]
 for u,v,k,A,l,B in edges:
  if u not in off:continue
  for a,b,h,X in [(u,v,k,A),(v,u,l,B)]:
   W=np.zeros((size[b],dim),dtype=np.int64);W[:,off[b]:off[b]+size[b]]=np.eye(size[b],dtype=np.int64);W[:,off[a]:off[a]+size[a]]=-lin(F,[[1]]if scalar else X,h);blocks.append(W)
 return (np.vstack(blocks)%p if blocks else np.zeros((0,dim),dtype=np.int64)),off,size

def oracle(F,ranks,edges,faces):
 # Independent direct graph equation approach, no spanning-tree transports or holonomy formula.
 m,p=F.m,F.p;L={};parents=list(range(len(ranks)))
 def find(x):
  while x!=parents[x]:x=parents[x]
  return x
 invert=True;rev=True;cocycle=True
 for u,v,k,A,l,B in edges:
  parents[find(u)]=find(v);X,Y=lin(F,A,k),lin(F,B,l);I=np.eye(ranks[u]*m,dtype=np.int64);L[u,v]=(X,k);L[v,u]=(Y,l)
  invert &= rank(X,p)==I.shape[0] and rank(Y,p)==I.shape[0]
  rev &= (k+l)%m==0 and np.array_equal(X@Y%p,I)and np.array_equal(Y@X%p,I)
 bad=[]
 for u,v,w in faces:
  X,k=L[u,v];Y,l=L[v,w];Z,h=L[u,w]
  if (k+l)%m!=h%m or not np.array_equal(Y@X%p,Z):bad.append((u,v,w))
 cocycle=not bad;ok=bool(invert and rev and cocycle);out={'invertible':bool(invert),'inverse_compatible':bool(rev),'triangle_cocycles':cocycle,'failed_triangles':bad,'valid_groupoid_data':ok}
 if not ok:return out
 C={}
 for v in range(len(ranks)):C.setdefault(find(v),[]).append(v)
 rs=[]
 for vs in sorted(C.values(),key=lambda z:z[0]):
  A,off,size=direct_blocks(F,vs,ranks,edges);B,_,_=direct_blocks(F,vs,ranks,edges,True)
  dim=sum(size.values());sdim=len(vs)*m;fix=null_basis(A,p);d=sdim-rank(B,p);assert d>0
  span_ranks=[]
  for v in vs:
   # Direct projection of actual full-chart nullspace, then close span under all K-basis scalars.
   span=[]
   for x in fix:
    a=x[off[v]:off[v]+size[v]];coords=[F.pack(a[i*m:(i+1)*m])for i in range(ranks[v])]
    for z in F.basis:span.append([x for w in coords for x in F.digits(F.oracle_mul(z,w))])
   rank_p=rank(np.array(span,dtype=np.int64).T,p) if span else 0;assert rank_p%m==0;span_ranks.append(rank_p//m)
  assert len(set(span_ranks))==1 and len(fix)==d*span_ranks[0]
  rs.append({'vertices':vs,'scalar_degree':d,'section_dimension_Fp':len(fix),'projected_K_span_ranks':span_ranks,'effective_full_gluing':all(r==ranks[v]for r,v in zip(span_ranks,vs))})
 out.update(components=rs,global_section_Fp_dimension=sum(x['section_dimension_Fp']for x in rs),scalar_equalizer_Fp_dimension=sum(x['scalar_degree']for x in rs),effective_full_gluing=all(x['effective_full_gluing']for x in rs));return out

def check(F,ranks,edges,faces):
 c,internal=candidate(F,ranks,edges,faces);o=oracle(F,ranks,edges,faces)
 assert all(c[k]==o[k]for k in ('invertible','inverse_compatible','triangle_cocycles','failed_triangles','valid_groupoid_data')),(c,o)
 if c['valid_groupoid_data']:
  assert all(c[k]==o[k]for k in ('global_section_Fp_dimension','scalar_equalizer_Fp_dimension','effective_full_gluing')),(c,o)
  for a,b in zip(c['components'],o['components']):assert a['vertices']==b['vertices']and a['scalar_degree']==b['scalar_degree']and a['kernel_invariant_K_dimension']==b['projected_K_span_ranks'][0]
 return c,o,internal

def make_edges(F,n,tree,extra,P):
 O=[];I=(eye(n),0)
 for u,v,H in [(u,v,I)for u,v in tree]+list(extra):
  T=chain(F,P[v],H,inverse(F,P[u]));U=inverse(F,T);O.append([u,v,T[1],T[0],U[1],U[0]])
 return O

def gauges(F,n,count,r,ks=None):
 ks=ks if ks is not None else [r.randrange(F.m)for _ in range(count)];return [(randomGL(F,n,r),k)for k in ks]

def gen(F,n,typ,i,r):
 I=(eye(n),0);J=(unipotent(n),0);k=1+(i%(F.m-1));S=(eye(n),k)
 if typ=='tree':
  N=3+i%3;tree=[(r.randrange(v),v)for v in range(1,N)];extra=[];face=[]
 elif typ in ('trivial_cycle','triangle_defect') and (typ=='triangle_defect'or i%2==0):N=3;tree=[(0,1),(1,2)];extra=[(0,2,J if typ=='triangle_defect'else I)];face=[(0,1,2)]
 elif typ in ('trivial_cycle','scalar_cycle','linear_holonomy','mixed_kernel'):
  N=5;tree=[(0,1),(1,2),(2,3),(0,4)];face=[(0,1,4)];H={'trivial_cycle':I,'scalar_cycle':S,'linear_holonomy':J,'mixed_kernel':S}[typ];extra=[(0,3,H),(1,4,I)]
  if typ=='mixed_kernel':extra.append((0,2,J))
 elif typ in('reverse_defect','singular_edge'):
  N=3+i%2;tree=[(r.randrange(v),v)for v in range(1,N)];extra=[];face=[]
 elif typ=='disconnected':
  N=5;tree=[(0,1),(2,3),(3,4)];extra=[(2,4,S if i%2==0 else J)];face=[]
 else:raise ValueError(typ)
 P=gauges(F,n,N,r);edges=make_edges(F,n,tree,extra,P)
 if typ=='reverse_defect':
  e=edges[i%len(edges)];e[5]=mm(F,unipotent(n),e[5])
 if typ=='singular_edge':e=edges[i%len(edges)];e[3][i%n]=[0]*n
 return [n]*N,edges,face

def hom_action(F,H,T,r,s):
 # T' M T^-1= B σ^k(M) A^-1 where H=(A,k),T=(B,k).
 A,k=H;B,l=T;assert k==l;Z=inv(F,A);cols=[]
 for i in range(s):
  for j in range(r):
   C=[[0]*r for _ in range(s)];C[i][j]=1;D=mm(F,mm(F,B,C),Z);cols.append([x for row in D for x in row])
 return [list(z)for z in zip(*cols)],k

def morph_candidate(F,ranks1,ranks2,E1,E2,faces,Ms):
 c1,I1=candidate(F,ranks1,E1,faces);c2,I2=candidate(F,ranks2,E2,faces);assert c1['valid_groupoid_data']and c2['valid_groupoid_data']
 M1,M2=maps(E1),maps(E2);ok=True
 for (u,v),(A,k)in M1.items():
  B,l=M2[u,v];assert k==l;ok &= mm(F,Ms[v],A)==mm(F,B,tw(F,Ms[u],k))
 ds=[]
 for a,b in zip(I1,I2):
  vs,P,Hs,ids=a;w,Q,Ts,jds=b;assert vs==w and ids==jds
  r,s=ranks1[vs[0]],ranks2[vs[0]];K=[hom_action(F,H,T,r,s)for H,T in zip(Hs,Ts)];d=kernel_span(F,K,r*s);ds.append({'vertices':vs,'Hom_Fp_dimension':d['global_section_Fp_dimension'],'kernel_Hom_K_dimension':d['kernel_invariant_K_dimension'],'scalar_degree':d['scalar_degree']})
 return {'compatible_morphism':bool(ok),'Hom_Fp_dimension':sum(d['Hom_Fp_dimension']for d in ds),'components':ds,'source_effective':c1['effective_full_gluing'],'target_effective':c2['effective_full_gluing']}

def morph_oracle(F,ranks1,ranks2,E1,E2,faces,Ms):
 m,p=F.m,F.p;r,s=ranks1[0],ranks2[0];assert set(ranks1)=={r}and set(ranks2)=={s};nv=len(ranks1);assert nv==len(ranks2)
 # Full-chart direct coefficient system; use independent polynomial-convolution field expansion.
 O1=oracle(F,ranks1,E1,faces);O2=oracle(F,ranks2,E2,faces);assert O1['valid_groupoid_data'] and O2['valid_groupoid_data']
 basis=[]
 for i in range(s):
  for j in range(r):
   for a in F.basis:
    W=[[0]*r for _ in range(s)];W[i][j]=a;basis.append(lin(F,W,0))
 M1,M2=maps(E1),maps(E2);X=[lin(F,M,0)for M in Ms];dim=len(basis);blocks=[];ok=True
 for (u,v),(A,k)in M1.items():
  B,l=M2[u,v];assert k==l;P,Q=lin(F,A,k),lin(F,B,l);ok &= np.array_equal(X[v]@P%p,Q@X[u]%p)
  # Reverse edge equations redundant (verified inverses); one orientation per undirected edge suffices for dimension.
  if u<v:
   A0=np.zeros((s*r*m*m,nv*dim),dtype=np.int64);A0[:,u*dim:(u+1)*dim]=np.column_stack([-(Q@Z).ravel()for Z in basis]);A0[:,v*dim:(v+1)*dim]=np.column_stack([(Z@P).ravel()for Z in basis]);blocks.append(A0)
 D=nv*dim-rank(np.vstack(blocks),p)
 return {'compatible_morphism':bool(ok),'Hom_Fp_dimension':D,'source_effective':O1['effective_full_gluing'],'target_effective':O2['effective_full_gluing']}

def gen_morph(F,i,valid,r):
 rnk=2+(i%3==0);snk=rnk if i%2 else 3;N=3;tree=[(0,1),(1,2)];faces=[];ks=[r.randrange(F.m)for _ in range(N)];P=gauges(F,rnk,N,r,ks);Q=gauges(F,snk,N,r,ks);k=1+(i%(F.m-1))
 if i%4==1:
  assert rnk==snk;H=(unipotent(rnk),k);T=(unipotent(snk),k);C=eye(rnk);C[0]=[0]*rnk;C[0][1]=1;C[1]=[0]*rnk
  # use a rank-one nilpotent E12 commuting with unipotent monodromy.
  C=[[0]*rnk for _ in range(snk)];C[0][1]=1
 else:
  H=(eye(rnk),k);T=(eye(snk),k);C=[[int(i0==j0==0)for j0 in range(rnk)]for i0 in range(snk)]
 E1=make_edges(F,rnk,tree,[(0,2,H)],P);E2=make_edges(F,snk,tree,[(0,2,T)],Q)
 Ms=[]
 for a,b in zip(P,Q):
  # Q_v C P_v^-1; domains differ in rank, but same scalar twist cancels.
  A,ka=a;B,kb=b;assert ka==kb;M=mm(F,mm(F,B,tw(F,C,kb)),inv(F,A));Ms.append(M)
 if not valid:Ms[0][0][0]=F.add(Ms[0][0][0],1)
 c=morph_candidate(F,[rnk]*N,[snk]*N,E1,E2,faces,Ms);o=morph_oracle(F,[rnk]*N,[snk]*N,E1,E2,faces,Ms)
 assert c['compatible_morphism']==o['compatible_morphism']==valid and c['Hom_Fp_dimension']==o['Hom_Fp_dimension'] and c['source_effective']==o['source_effective']and c['target_effective']==o['target_effective'],(c,o)
 return {'input':{**F.meta(),'family':'valid_morphism'if valid else'invalid_morphism','rank_source':rnk,'rank_target':snk,'source_edges':E1,'target_edges':E2,'faces':faces,'maps':Ms},'status':'pass'if valid else'refused','criterion':c,'independent_direct_oracle':o}

def make_case(i,typ,r):
 p=(2,3,5)[i%3];m=2+(i//3)%3;F=getfield(p,m);n=2+(i//9)%2
 if typ.endswith('morphism'):return gen_morph(F,i,typ=='valid_morphism',r)
 ranks,edges,faces=gen(F,n,typ,i,r);c,o,_=check(F,ranks,edges,faces)
 if typ in('tree','trivial_cycle','scalar_cycle'):
  assert c['valid_groupoid_data']and c['effective_full_gluing'];status='pass'
 elif typ in('linear_holonomy','mixed_kernel'):
  assert c['valid_groupoid_data']and not c['effective_full_gluing'];status='counterexample'
 elif typ=='disconnected':
  assert c['valid_groupoid_data']and len(c['components'])==2 and c['effective_full_gluing']==(i%2==0);status='pass'if i%2==0 else'counterexample'
 elif typ=='triangle_defect':assert c['invertible']and c['inverse_compatible']and not c['triangle_cocycles'];status='refused'
 elif typ=='reverse_defect':assert c['invertible']and not c['inverse_compatible'];status='refused'
 else:assert not c['invertible'];status='refused'
 return {'input':{**F.meta(),'family':typ,'ranks':ranks,'edges':edges,'faces':faces},'status':status,'criterion':c,'independent_direct_oracle':o}

def main():
 r=random.Random(SEED);cases=[];seen=set();families=[('tree',2000),('trivial_cycle',2000),('scalar_cycle',2000),('linear_holonomy',2000),('mixed_kernel',1500),('triangle_defect',1500),('reverse_defect',1000),('singular_edge',1000),('disconnected',1000),('valid_morphism',1000),('invalid_morphism',1000)];t=time.monotonic();i=32000
 # Incremental NDJSON checkpoint, compact JSON array written at final completion only.
 with (R/'checkpoint.jsonl').open('w')as fp:
  for typ,count in families:
   for j in range(count):
    for _ in range(30):
     c=make_case(j,typ,r);h=hashlib.sha256(json.dumps({k:v for k,v in c['input'].items()if k!='family'},sort_keys=True,separators=(',',':')).encode()).hexdigest()
     if h not in seen:seen.add(h);break
    else:raise RuntimeError('semantic duplicate generation')
    c['id']=i;i+=1;cases.append(c);fp.write(json.dumps(c,separators=(',',':'))+'\n')
    if i%500==0:fp.flush();print(i-1,typ,'elapsed',round(time.monotonic()-t,2),flush=True)
 assert i==48000 and len(cases)==len(seen)==16000
 by=Counter(c['input']['family']for c in cases);sta=Counter(c['status']for c in cases);valid=[c for c in cases if c['criterion'].get('valid_groupoid_data')];out={'ids':[32000,47999],'cases':16000,'distinct_semantic_inputs':len(seen),'families':dict(by),'status':dict(sta),'valid_groupoid_data_excluding_morphism_objects':len(valid),'effective_full_gluing':sum(c['criterion']['effective_full_gluing']for c in valid),'valid_groupoid_data_not_effective_full_gluing':sum(not c['criterion']['effective_full_gluing']for c in valid),'seconds':time.monotonic()-t,'scope':'finite graph groupoid semilinear module equalizer, scalar-kernel effective gluing, direct full-chart oracle; not absolute shtuka or scheme Čech descent'}
 (R/'cases.json').write_text(json.dumps(cases,separators=(',',':'))+'\n');(R/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
if __name__=='__main__':main()
