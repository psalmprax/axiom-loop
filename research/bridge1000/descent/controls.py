"""Supplementary direct witness and exhaustive rank-two GF(4) local compatibility audit.
Not part of the 160 assigned input count.
"""
from descent import *
from itertools import product
F=getfield(2,12);A=eye(3);B=[[1,1,0],[0,1,1],[0,0,1]]
c,o=check(F,A,2,B,3)
assert c['invertible'] and c['norm_a'] and c['norm_b'] and c['commute'] and not c['overlap_equal']
assert c['intersection_action_powers']==[3,2] and o['fixed_Fp_dimension']==2
w={'field':F.meta(),'rank':3,'a':2,'b':3,'A':A,'B':B,'criterion':c,'independent_oracle':o,'common_overlap_sigma_power':6,'A_power3_matrix':power(F,(A,2),3)[0],'B_power2_matrix':power(F,(B,3),2)[0]}
F=getfield(2,2);I=(eye(2),0);GL=[];local=[]
for a,b,c,d in product(range(F.q),repeat=4):
 X=[[a,b],[c,d]];L=lin(F,X,1);valid=inv(F,X)is not None;assert valid==(rank(L,F.p)==4)
 if valid:
  GL.append(X);norm=power(F,(X,1),2)==I;assert norm==np.array_equal(L@L%2,np.eye(4,dtype=np.int64))
  if norm:local.append(X)
counts=Counter()
for A,B in product(local,repeat=2):
 c,o=check(F,A,1,B,1);counts['pairs']+=1;counts['valid' if c['valid']else'invalid']+=1
 if c['commute'] and not c['overlap_equal']:counts['commuting_overlap_conflicts']+=1
 assert c['valid']==(A==B)
out={'direct_overlap_witness':w,'exhaustive_GF4_rank2':{'all_matrices':256,'invertible':len(GL),'local_cocycles':len(local),**dict(counts)},'scope':'Supplementary controls outside assigned 160 cases'}
(R/'controls.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='direct_overlap_witness'});print('direct',w)
