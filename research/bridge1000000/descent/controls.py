"""Independent exhaustive completion enumeration for small coordinate overlaps.
Supplemental direct controls, not additional numbered cases.
"""
from coordinate import *
from itertools import product

def packed_from_images(A,r,c):
 return direct_images(r,c,A)

def complete_tables(n,N):
 # Oracle enumerates actual chart isomorphisms from one root via literal basis image maps,
 # independent of graph transport or closed-form GL count.
 Is=ident(n);G=[]
 for A in range(1<<(n*n)):
  x=direct_images(n,n,A)
  if len(set(x))==1<<n:G.append(x)
 identity=tuple(range(1<<n));inverse={a:tuple(a.index(i)for i in identity)for a in G}
 out=[]
 for rest in product(G,repeat=N-1):
  P=(identity,)+rest;allpair={}
  for i,j in combinations(range(N),2):allpair[i,j]=tuple(P[j][v]for v in inverse[P[i]])
  out.append(allpair)
 return G,out

def exhaustive(N,pairs):
 n=2;G,full=complete_tables(n,N);raw={direct_images(n,n,A):A for A in range(1<<(n*n))if len(set(direct_images(n,n,A)))==1<<n};count=Counter()
 for choices in product([None]+G,repeat=len(pairs)):
  E=[];known={}
  for (u,v),x in zip(pairs,choices):
   if x is None:continue
   A=raw[x];B=raw[tuple(x.index(i)for i in range(1<<n))];E.append([u,v,A,B]);known[u,v]=x
  a=site_candidate([[n]*N,E]);b=site_oracle([[n]*N,E]);assert a==b
  exact=sum(all(z[k]==v for k,v in known.items())for z in full)
  pred=a.get('completion_count',0);assert exact==pred,(N,E,a,pred,exact)
  count['tested']+=1;count['completion_exists']+=exact>0;count['unique_completion']+=exact==1;count['no_completion']+=exact==0;count['raw_effective']+=a.get('full_raw_effective',False)
 return {'possible_complete_tables':len(full),**count}

three=exhaustive(3,list(combinations(range(3),2)))
square=exhaustive(4,[(0,1),(1,2),(2,3),(0,3)])
assert three['tested']==343 and square['tested']==2401
# Same actual coordinate support, missing compare: GL1 has one element but raw equalizer dimension two.
rank1=site_candidate([[1,1],[]]);assert rank1['completion_count']==1 and rank1['raw_rank']==2 and not rank1['full_raw_effective']
rank2=site_candidate([[2,2],[]]);assert rank2['completion_count']==6 and rank2['raw_rank']==4 and not rank2['full_raw_effective']
mismatch=site_candidate([[1,2],[]]);assert not mismatch['completion_exists']and mismatch['raw_rank']==3
zero=site_candidate([[0,0],[]]);assert zero['completion_count']==1 and zero['full_raw_effective']
# Complete chart overlap rank mismatch (not merely absent comparison) must refuse.
rect=site_candidate([[1,2],[[0,1,1,1]]]);rect2=site_oracle([[1,2],[[0,1,1,1]]]);assert rect==rect2 and not rect['rank_match']and not rect['valid_local']
# Coordinate product, uncovered point: local rank map can look fully effective, but cannot recover omitted factor.
missing=check_sites([[[1,1],[[0,1,1,1]]],[[-1,-1],[]]]);assert missing['raw_effective_all_charts']and not missing['full_unique_global_descent']
# Square nontrivial holonomy with no triangle declared at point.
I=ident(2);J=transvection(2);E=[[0,1,I,I],[0,3,J,J],[1,2,I,I],[2,3,I,I]];hole=site_candidate([[2]*4,E]);assert hole['valid_local']and not hole['all_components_coherent']and not hole['completion_exists']and hole['raw_rank']==1
out={'exhaustive_rank2_three_charts':three,'exhaustive_rank2_square':square,'direct_controls':{'rank1_unique_completion_raw_ineffective':rank1,'rank2_multiple_completion':rank2,'disconnected_rank_mismatch':mismatch,'rank_zero_disconnected_effective':zero,'supplied_rectangular_rank_mismatch':rect,'uncovered_coordinate':missing,'square_holonomy':hole},'scope':'Supplementary controls outside160000 numbered cases'}
(R/'controls.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='direct_controls'},flush=True)
