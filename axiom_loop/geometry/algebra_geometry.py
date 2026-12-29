"""Discover semisimple product-field geometry in a binary bilinear tensor.
Idempotents are found by the exact linear equation E²=E in the normalized
commutative matrix algebra. Orthogonal primitive components are recovered
without supplying a partition or field labels. Unsupported non-semisimple
or nonassociative maps are refused.
"""
from random import Random
from .charts import Basis,combine
from .field_geometry import mm,flatten,unflatten,inverse_cols,rank_square,kernel,discover_tensor,pull_mask,verify_terms,verify_field

def discover_product_algebra(table,*,limit=4096,seed=532):
    n=len(table);zero=(0,)*n;I=tuple(1<<j for j in range(n))
    if n<1 or n>32 or any(len(r)!=n for r in table):raise ValueError("square tensor")
    flat=[flatten(row,n)for row in table]
    if len(Basis(flat))!=n:return None
    r=Random(seed);masks=[1<<i for i in range(n)]+[(1<<n)-1]+[r.randrange(1,1<<n)for _ in range(limit)]
    if n<=12:masks+=list(range(1,1<<n))
    ref=None
    for m in dict.fromkeys(masks):
        a=unflatten(combine(flat,m),n)
        if rank_square(a)==n:ref=a;break
    if ref is None:return None
    inv=inverse_cols(ref);T=[mm(inv,row)for row in table];F=[flatten(t,n)for t in T];B=Basis(F)
    identity=flatten(I,n)
    if B.reduce(identity)[0]:return None
    for i in range(n):
        for j in range(i,n):
            x=mm(T[i],T[j])
            if x!=mm(T[j],T[i])or B.reduce(flatten(x,n))[0]:return None
    # In characteristic two, the squaring map is linear on a commuting algebra.
    idem=kernel([flatten(mm(t,t),n)^v for t,v in zip(T,F)])
    if len(idem)<=1:return None
    comps=[I]
    for m in idem:
        e=unflatten(combine(F,m),n);new=[]
        for a in comps:
            x=mm(a,e);y=tuple(u^v for u,v in zip(a,x))
            if x!=zero:new.append(x)
            if y!=zero:new.append(y)
        comps=new
    if len(comps)!=len(idem):return None
    if any(mm(e,e)!=e for e in comps):raise AssertionError("idempotent")
    for j,e in enumerate(comps):
        if any(mm(e,f)!=zero for f in comps[j+1:]):raise AssertionError("orthogonal")
    if tuple(combine([e[i]for e in comps],(1<<len(comps))-1)for i in range(n))!=I:raise AssertionError("complete projector")
    result=[];terms=[]
    for e in comps:
        # Right component basis from projector image.
        R=[];RB=Basis()
        for v in e:
            if RB.add(v,1<<len(R)):R.append(v)
        d=len(R)
        if d<1:return None
        rmap=[RB.reduce(v)[1]for v in e]
        # Left component matrix coordinates.
        L=[];LB=Basis()
        for a in T:
            m=mm(e,a);z=flatten(m,n)
            if LB.add(z,1<<len(L)):L.append(m)
        if len(L)!=d:return None
        lmap=[]
        for a in T:
            z,m=LB.reduce(flatten(mm(e,a),n))
            if z:return None
            lmap.append(m)
        sub=[]
        for a in L:
            row=[]
            for b in R:
                z,m=RB.reduce(combine(a,b))
                if z:return None
                row.append(m)
            sub.append(row)
        f=discover_tensor(sub)
        if not f['recognized']:return None
        out=[combine(ref,v)for v in R]
        tt=[(pull_mask(a,lmap),pull_mask(b,rmap),combine(out,w))for a,b,w in f['terms']]
        if any(not all(x)for x in tt):return None
        terms+=tt
        result.append(dict(dimension=d,idempotent=e,left_map=lmap,right_map=rmap,output_map=out,field=f,component_tensor=sub))
    if not verify_terms(table,terms):raise AssertionError("product algebra reconstruction")
    result=dict(recognized=True,geometry='product_fields',dimension=n,idempotents=len(comps),components=result,rank=len(terms),terms=terms,verified_basis_pairs=n*n)
    if not verify_product_algebra(table,result):raise AssertionError("independent product geometry")
    return result

def verify_product_algebra(table,c):
    """Independently verify the direct product reconstruction, all component
    field certificates, and invertible combined input/output coordinate maps."""
    n=len(table);left=[];right=[];out=[];terms=[];total=0
    for part in c['components']:
        d=part['dimension'];total+=d
        if d<1 or len(part['left_map'])!=n or len(part['right_map'])!=n or len(part['output_map'])!=d:return False
        if not verify_field(part['component_tensor'],part['field']['certificate']):return False
        if not verify_terms(part['component_tensor'],part['field']['terms']):return False
        left.append(part['left_map']);right.append(part['right_map']);out+=part['output_map']
        terms.extend((pull_mask(a,part['left_map']),pull_mask(b,part['right_map']),combine(part['output_map'],w))for a,b,w in part['field']['terms'])
    if total!=n or len(Basis(out))!=n:return False
    def packed(maps):
        values=[0]*n;shift=0
        for part,M in zip(c['components'],maps):
            for i,v in enumerate(M):values[i]|=v<<shift
            shift+=part['dimension']
        return values
    if len(Basis(packed(left)))!=n or len(Basis(packed(right)))!=n:return False
    return verify_terms(table,terms) and verify_terms(table,c['terms'])
