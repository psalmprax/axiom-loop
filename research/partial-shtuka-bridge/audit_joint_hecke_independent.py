"""Independent reviewer replay, portable standalone bridge path."""
import sys,json,copy,itertools
import joint_hecke_admission as j
from modular_realization import dimension,hecke_matrix
count=0; prim=0
for w,places,pp in [(24,[13,19],(2,2)),(36,[7,17],(3,1)),(48,[5,13],(5,1))]:
 p,k=pp;q=p**k;n=dimension(w)
 C=[list(row) for row in j._identity(n)]
 Ci=[list(row) for row in j._identity(n)]
 C[1][0]=-3;Ci[1][0]=3
 O=j.chart_operators(w,places,p,k,C,Ci)
 raw=[]
 for place in places:
  M=hecke_matrix(w,place);raw.append([[int(M[i,z]) for z in range(n)] for i in range(n)])
 for labels in itertools.product(range(q),repeat=len(places)):
  args=(w,places,labels,p,k,C,Ci,O)
  E=j.build_admission(*args)
  assert j.verify_admission(*args,E)
  oracle=[v for v in itertools.product(range(q),repeat=n) if all(all((sum(x*y for x,y in zip(row,v))-L*v[i])%q==0 for i,row in enumerate(A)) for A,L in zip(raw,labels))]
  N=sum(any(x%p for x in v) for v in oracle)
  assert E["joint_evidence"]["certificate"]["count"]==len(oracle)
  assert E["joint_evidence"]["certificate"]["primitive_count"]==N
  assert E["admitted_eigenline"] is (N>0)
  count+=1;prim+=N>0
mut={}
for field,val in [("prime",float(p)),("weight",float(w)),("depth",True),("places",[float(x) for x in places]),("admitted_eigenline",1),("operators",[]),("chart",[[float(x) for x in row] for row in C]),("joint_source_sha256","x")]:
 ee=copy.deepcopy(E);ee[field]=val
 mut[field]=j.verify_admission(*args,ee)
for name,mod in [("nonintegral_inverse",(w,places,labels,p,k,C,[[x+q if i==0 and z==0 else x for z,x in enumerate(row)] for i,row in enumerate(Ci)],O)),
                 ("bool_p",(w,places,labels,True,k,C,Ci,O)),
                 ("bool_k",(w,places,labels,p,True,C,Ci,O)),
                 ("float_label",(w,places,[float(x) for x in labels],p,k,C,Ci,O)),
                 ("reordered_ops",(w,places,labels,p,k,C,Ci,O[::-1])),
                 ("different_label",(w,places,[(labels[0]+1)%q,labels[1]],p,k,C,Ci,O))]:
 mut[name]=j.verify_admission(*mod,E)
assert not any(mut.values()),mut
print(json.dumps({"fresh_label_tuples":count,"primitive_admissions":prim,"mutations_accepted":mut},indent=2))
