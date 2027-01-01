"""Independent replay for bounded implicit-geometry certificates.

No import from the proposer. Rebuild local monomial ordering recursively,
evaluate each relation on disjoint exact blocks, replay minors and prove
rank completion through modular spans of valid polynomial multiples.
"""
from fractions import Fraction
from itertools import combinations
from math import comb,gcd
from hashlib import sha256
import json
import numpy as np

P=(65521,65519,65497)


def _rows(data,width=None):
    if not isinstance(data,(list,tuple)) or not 1<=len(data)<=2048:raise ValueError("row bounds")
    out=[]
    for row in data:
        if width is None:width=len(row)
        if not 1<=width<=24 or len(row)!=width:raise ValueError("row shape")
        vals=[]
        for x in row:
            if type(x) not in (int,str,Fraction) or type(x) is str and len(x)>90:raise ValueError("rational input")
            q=Fraction(x)
            if type(x) is str and str(q)!=x:raise ValueError("noncanonical rational")
            if max(q.numerator.bit_length(),q.denominator.bit_length())>128:raise ValueError("rational bound")
            vals.append(q)
        out.append(tuple(vals))
    return tuple(out)


def _digest(rows):
    return sha256(json.dumps([[str(x) for x in row] for row in rows],separators=(',',':')).encode()).hexdigest()


def _basis(n,d):
    def homogeneous(k,b):
        if k==1:return [(b,)]
        return [(first,)+tail for first in range(b,-1,-1) for tail in homogeneous(k-1,b-first)]
    return tuple(e for b in range(d+1) for e in homogeneous(n,b))


def _poly(record,width,degree,max_scope):
    if not isinstance(record,list) or not record or len(record)>comb(max_scope+degree,degree):
        raise ValueError("relation shape")
    result={};prev=None
    for term in record:
        if not isinstance(term,list) or len(term)!=2:raise ValueError("term shape")
        e,c=term
        if not isinstance(e,list) or len(e)!=width or any(type(k) is not int or k<0 for k in e) or sum(e)>degree:
            raise ValueError("exponent bound")
        if type(c) is not str or len(c)>1300:raise ValueError("coefficient bound")
        v=int(c)
        if not v or str(v)!=c or v.bit_length()>4096:raise ValueError("coefficient canonical")
        e=tuple(e)
        if prev is not None and e<=prev:raise ValueError("term order")
        result[e]=v;prev=e
    # Primitive sign convention is graded dictionary order in the proposer,
    # not lexicographic exponent order; either sign is accepted here.
    if gcd(*map(abs,result.values()))!=1 or len(_support(result))>max_scope:
        raise ValueError("nonprimitive or oversized scope")
    return result


def _support(poly):return frozenset(i for e in poly for i,degree in enumerate(e) if degree)


def _eval(poly,row):
    z=Fraction(0)
    for e,c in poly.items():
        term=Fraction(c)
        for x,k in zip(row,e):
            if k:term*=x**k
        z+=term
    return z


def _monomial_mod(row,e,p):
    z=1
    for x,k in zip(row,e):
        if k:
            z=z*pow((x.numerator*pow(x.denominator,-1,p))%p,k,p)%p
    return z


def _rank_columns(matrix,p):
    """Independent column-first normalized elimination."""
    if not matrix:return 0
    a=np.asarray(matrix,dtype=np.int64).T.copy()
    # Row elimination of transposed matrix is independent of proposer
    # row ordering and chosen pivot indices.
    rank=0
    for j in range(a.shape[1]):
        nz=np.flatnonzero(a[rank:,j])
        if not len(nz):continue
        i=rank+int(nz[0]);row=a[i].copy();a[i]=a[rank];a[rank]=row
        a[rank,j:]=(a[rank,j:]*pow(int(a[rank,j]),-1,p))%p
        if rank+1<len(a):
            a[rank+1:,j:]=(a[rank+1:,j:]-a[rank+1:,j,None]*a[rank,j:])%p
        rank+=1
        if rank==len(a):break
    return rank


def _replay_leading_minors(matrix,p):
    """No-pivot LU verifies every leading principal minor at once."""
    a=np.asarray(matrix,dtype=np.int64).copy()
    if not a.size:return
    for j in range(len(a)):
        v=int(a[j,j])
        if not v:raise ValueError("rank minor or graded prefix not invertible")
        if j+1<len(a):
            multiplier=a[j+1:,j]*pow(v,-1,p)%p
            a[j+1:,j+1:]=(a[j+1:,j+1:]-multiplier[:,None]*a[j,j+1:])%p


def _coordinate_powers(rows,p,degree):
    x=np.array([[q.numerator*pow(q.denominator,-1,p)%p for q in row] for row in rows],dtype=np.int64)
    values=[np.ones_like(x),x]
    for i in range(2,degree+1):values.append(values[-1]*x%p)
    return values


def _minor_from_coordinates(powers,rr,cc,b,scope,p):
    out=np.ones((len(rr),len(cc)),dtype=np.int64)
    indices=np.array(rr,dtype=np.int64)
    for j,k in enumerate(cc):
        for v,d in enumerate(b[k]):
            if d:out[:,j]=out[:,j]*powers[d][indices,scope[v]]%p
    return out

def verify(certificate,observations,*,adjudication,forward,replication):
    """Return exact training-space completeness and separately held-out status."""
    if certificate.get("schema")!="implicit-geometry-v2":raise ValueError("certificate schema")
    rows=_rows(observations);width=len(rows[0]);degree=certificate.get("degree");scope_max=certificate.get("max_scope")
    if certificate.get("width")!=width or type(degree) is not int or not 1<=degree<=4 or type(scope_max) is not int or not 1<=scope_max<=min(4,width):
        raise ValueError("certificate bounds")
    if certificate.get("observations_sha256")!=_digest(rows) or certificate.get("observed_rows")!=len(rows):
        raise ValueError("training binding mismatch")
    splits=dict(train=rows,adjudication=_rows(adjudication,width),forward=_rows(forward,width),replication=_rows(replication,width))
    seen=set()
    for block in splits.values():
        u=set(block)
        if seen&u:raise ValueError("overlapping evidence blocks")
        seen.update(u)
    records=certificate.get("generators")
    if not isinstance(records,list) or len(records)>4096:raise ValueError("generator count")
    polys=[_poly(q,width,degree,scope_max) for q in records]
    statuses=[]
    for i,poly in enumerate(polys):
        passes={k:all(_eval(poly,row)==0 for row in rs) for k,rs in splits.items()}
        if not passes["train"]:raise ValueError("false training witness")
        statuses.append(dict(index=i,passes=passes,admitted=all(passes.values())))
    expected=list(scope for k in range(1,scope_max+1) for scope in combinations(range(width),k))
    charts=certificate.get("charts")
    if not isinstance(charts,list) or len(charts)!=len(expected) or len(expected)>10000:raise ValueError("chart coverage")
    # Replay every rank lower bound and every generator-span upper witness.
    checked=0;rank_verified=0;power_cache={}
    for chart,scope in zip(charts,expected):
        if chart.get("scope")!=list(scope):raise ValueError("chart order")
        b=_basis(len(scope),degree);n=len(b);rank=chart.get("rank");p=chart.get("prime");ns=chart.get("screen_rows")
        if chart.get("columns")!=n or type(rank) is not int or not 0<=rank<=min(n,len(rows)) or p not in P:
            raise ValueError("rank bounds")
        if type(ns) is not int or not rank<=ns<=len(rows):raise ValueError("screen bounds")
        rr,cc=chart.get("minor_rows"),chart.get("minor_columns")
        if not isinstance(rr,list) or not isinstance(cc,list) or len(rr)!=rank or len(cc)!=rank or len(set(rr))!=rank or len(set(cc))!=rank:
            raise ValueError("minor indices")
        if any(type(i) is not int or not 0<=i<ns for i in rr) or any(type(i) is not int or not 0<=i<n for i in cc):
            raise ValueError("minor range")
        if p not in power_cache:power_cache[p]=_coordinate_powers(rows,p,degree)
        minor=_minor_from_coordinates(power_cache[p],rr,cc,b,scope,p)
        _replay_leading_minors(minor,p)
        rank_verified+=1
        # Independently generate all admitted fitting polynomial multiples.
        # Rank over any good prime gives a rational lower bound on their span.
        ranks=[];nullities=[]
        for limit in range(1,degree+1):
            basis=_basis(len(scope),limit);size=len(basis)
            pr=sum(j<size for j in cc);ranks.append(pr);nullities.append(size-pr)
            # Single no-pivot elimination above certifies every prefix.
            index={e:j for j,e in enumerate(basis)};vectors=[]
            for poly in polys:
                if not _support(poly).issubset(scope):continue
                local=[(tuple(e[i] for i in scope),v) for e,v in poly.items()]
                d=max(sum(e) for e,v in local)
                if d>limit:continue
                for shift in _basis(len(scope),limit-d):
                    vec=[0]*size
                    for e,v in local:vec[index[tuple(x+y for x,y in zip(e,shift))]]=v
                    vectors.append(vec)
            needed=size-pr;observed_rank=0
            for prime in P:
                z=[[x%prime for x in v] for v in vectors]
                observed_rank=max(observed_rank,_rank_columns(z,prime))
                if observed_rank>=needed:break
            if observed_rank!=needed:raise ValueError("graded chart span incomplete")
        if chart.get("graded_ranks")!=ranks or chart.get("graded_nullities")!=nullities:
            raise ValueError("graded dimension mismatch")
        checked+=1
    return dict(observed_chart_space_complete=checked==len(charts),certified_charts=checked,
        rank_minors_replayed=rank_verified,relations=len(polys),admitted=sum(x["admitted"] for x in statuses),
        relations_status=statuses,split_sha256={k:_digest(v) for k,v in splits.items()})
