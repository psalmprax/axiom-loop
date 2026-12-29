"""Discover two hidden finite-field projections in a joint Frobenius
product tensor. Input is an exact full-rank slice census. The resulting
field/isomorphism certificate is independently checkable without a census.
"""
from .field_geometry import *
from .charts import Basis,combine

def significant(table,space):
    B=Basis(space);rows=[v for v,m in B.rows.values()]
    return [[sum(((x&p).bit_count()%2)<<j for j,p in enumerate(rows))for x in r]for r in table],rows
def recover_pair(table,full):
    n=len(table);full=set(full)
    if len(full)!=2*((1<<n)-1):return None
    h=min(full);S={0}|{x for x in full if x==h or x^h in full};T={0}|(full-(S-{0}))
    if len(S)!=1<<n or len(T)!=1<<n or (S&T)!={0}:return None
    Bs,Bt=Basis(S),Basis(T)
    if len(Bs)!=n or len(Bt)!=n or len(Basis(list(S)+list(T)))!=2*n:return None
    a,pa=significant(table,S);b,pb=significant(table,T)
    ca,cb=recover_field(a),recover_field(b)
    if ca is None or cb is None:return None
    assert verify_field(a,ca)and verify_field(b,cb)
    p1,p2=ca['modulus'],cb['modulus']
    # Relative left map should be a scaled field isomorphism; recover it
    # directly from the two normalized left-coordinate charts.
    A=mm(cb['left'],inverse_cols(ca['left']));scale=A[0];iv=fpow(scale,(1<<n)-2,p2)
    phi=[pmul(x,iv,p2)for x in A]
    if any(combine(phi,pmul(1<<i,1<<j,p1))!=pmul(phi[i],phi[j],p2)for i in range(n)for j in range(n)):return None
    R=mm(inverse_cols(phi),mm(cb['right'],inverse_cols(ca['right'])));rscale=R[0];ri=fpow(rscale,(1<<n)-2,p1)
    right=[pmul(x,ri,p1)for x in R]
    ks=[k for k in range(n)if right==[fpow(1<<i,1<<k,p1)for i in range(n)]]
    if len(ks)!=1:return None
    return dict(n=n,first_projection=pa,second_projection=pb,field1=ca,field2=cb,relative_frobenius=ks[0],left_isomorphism=phi,right_scale=rscale,full_rank_masks=len(full),projection_rank=n,verified_basis_pairs=2*n*n)

def verify_pair(table,c):
    n=len(table)
    if n!=c['n']or len(c['first_projection'])!=n or len(c['second_projection'])!=n:return False
    pa,pb=c['first_projection'],c['second_projection']
    if len(Basis(pa+pb))!=2*n:return False
    def proj(P):return [[sum(((x&p).bit_count()%2)<<j for j,p in enumerate(P))for x in r]for r in table]
    ca,cb=c['field1'],c['field2']
    if not verify_field(proj(pa),ca)or not verify_field(proj(pb),cb):return False
    p1,p2=ca['modulus'],cb['modulus'];phi=c['left_isomorphism']
    if len(phi)!=n or len(Basis(phi))!=n or phi[0]!=1:return False
    for i in range(n):
        for j in range(n):
            if combine(phi,pmul(1<<i,1<<j,p1))!=pmul(phi[i],phi[j],p2):return False
    A=mm(cb['left'],inverse_cols(ca['left']));scale=A[0]
    if list(A)!=[pmul(x,scale,p2)for x in phi]:return False
    R=mm(inverse_cols(phi),mm(cb['right'],inverse_cols(ca['right'])))
    k=c['relative_frobenius'];s=c['right_scale']
    if not 0<=k<n or not s:return False
    return list(R)==[pmul(s,fpow(1<<i,1<<k,p1),p1)for i in range(n)]
