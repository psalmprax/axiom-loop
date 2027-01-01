"""Bounded exact implicit polynomial relation discovery by local chart quotients.

The proposer sees rational observations, not a response variable, equations,
causal ordering or held-out labels. Modular nonsingular minors certify
rank lower bounds; exact rational nullspaces certify the matching upper
bounds. Previously found equations and their monomial multiples are
reused as a quotient basis instead of rediscovering the same relations.

Completeness is only for the finite observed relation spaces and the
declared variable-support/degree chart collection, not unrestricted laws.
"""
from fractions import Fraction
from itertools import combinations, combinations_with_replacement
from math import gcd,lcm,comb
from hashlib import sha256
import json
import numpy as np

PRIMES=(65521,65519,65497) # fixed primes, products fit signed int64


def monomials(width,degree):
    out=[]
    for d in range(degree+1):
        for inds in combinations_with_replacement(range(width),d):
            e=[0]*width
            for i in inds:e[i]+=1
            out.append(tuple(e))
    return tuple(out)


def rational_rows(rows,*,minimum=1):
    if not isinstance(rows,(list,tuple)) or not minimum<=len(rows)<=2048:
        raise ValueError("observation row count")
    width=len(rows[0]);out=[]
    if not 1<=width<=24:raise ValueError("coordinate width")
    for row in rows:
        if len(row)!=width:raise ValueError("ragged observations")
        vals=[]
        for x in row:
            if type(x) not in (int,str,Fraction):
                raise ValueError("exact int, canonical rational string or Fraction required")
            if type(x) is str and len(x)>90:raise ValueError("oversized rational")
            q=Fraction(x)
            if type(x) is str and str(q)!=x:raise ValueError("noncanonical rational")
            if max(q.numerator.bit_length(),q.denominator.bit_length())>128:
                raise ValueError("rational coordinate bit limit")
            vals.append(q)
        out.append(tuple(vals))
    return tuple(out)


def data_digest(rows):
    return sha256(json.dumps([[str(x) for x in row] for row in rows],separators=(',',':')).encode()).hexdigest()


def mod_lift(rows,terms,p):
    x=np.array([[int(v.numerator%p)*pow(int(v.denominator%p),-1,p)%p for v in row] for row in rows],dtype=np.int64)
    powers={0:np.ones_like(x),1:x}
    for k in range(2,max(max(e) for e in terms)+1):powers[k]=powers[k-1]*x%p
    a=np.ones((len(rows),len(terms)),dtype=np.int64)
    for j,e in enumerate(terms):
        col=a[:,j]
        for i,k in enumerate(e):
            if k:col[:]=col*powers[k][:,i]%p
    return a


def rank_minor(a,p):
    """Row elimination; record an actual nonsingular original-row minor."""
    a=np.array(a,dtype=np.int64,copy=True)
    order=list(range(len(a)));rows=[];cols=[];r=0
    for j in range(a.shape[1]):
        nz=np.flatnonzero(a[r:,j])
        if not len(nz):continue
        i=r+int(nz[0])
        if i!=r:
            a[[r,i]]=a[[i,r]];order[r],order[i]=order[i],order[r]
        pivot=int(a[r,j]);rows.append(order[r]);cols.append(j)
        if r+1<len(a):
            ratio=a[r+1:,j]*pow(pivot,-1,p)%p
            a[r+1:,j:]=(a[r+1:,j:]-ratio[:,None]*a[r,j:])%p
        r+=1
        if r==len(a):break
    return tuple(rows),tuple(cols)


def _values(row,terms):
    powers=[tuple(x**j for j in range(1+max(e[i] for e in terms))) for i,x in enumerate(row)]
    out=[]
    for e in terms:
        z=Fraction(1)
        for i,j in enumerate(e):
            if j:z*=powers[i][j]
        out.append(z)
    return out


def _kernel(rows,local_terms,pivrows,pivcols):
    """Exact rectangular solve on the modularly certified pivot minor."""
    a=[_values(rows[i],local_terms) for i in pivrows];n=len(local_terms)
    for r,j in enumerate(pivcols):
        k=next(k for k in range(r,len(a)) if a[k][j])
        a[r],a[k]=a[k],a[r];z=a[r][j];a[r]=[v/z for v in a[r]]
        for k in range(len(a)):
            if k==r or not a[k][j]:continue
            z=a[k][j];a[k]=[x-z*y for x,y in zip(a[k],a[r])]
    out=[]
    for j in range(n):
        if j in pivcols:continue
        v={j:Fraction(1)}
        for r,i in enumerate(pivcols):
            if a[r][j]:v[i]=-a[r][j]
        out.append(v)
    return out


def _vanishes(rows,terms,v):
    chosen=tuple(terms[j] for j in v);coeff=tuple(v.values())
    for row in rows:
        if sum((a*b for a,b in zip(coeff,_values(row,chosen))),Fraction(0)):
            return False
    return True


class Span:
    def __init__(self):self.pivots={}
    def reduce(self,v):
        v=dict(v)
        for j,row in sorted(self.pivots.items()):
            if j not in v:continue
            a=v[j]
            for k,b in row.items():
                q=v.get(k,Fraction(0))-a*b
                if q:v[k]=q
                elif k in v:del v[k]
        return v
    def add(self,v):
        v=self.reduce(v)
        if not v:return False
        j=min(v);a=v[j];self.pivots[j]={k:b/a for k,b in v.items()}
        return True
    @property
    def rank(self):return len(self.pivots)


def _primitive(v):
    den=lcm(*(q.denominator for q in v.values()))
    v={j:int(q*den) for j,q in v.items() if q}
    common=gcd(*map(abs,v.values()))
    sign=1 if v[min(v)]>0 else -1
    return {j:sign*q//common for j,q in v.items()}


def _scope(terms):
    return frozenset(i for e in terms for i,k in enumerate(e) if k)


def _multiples(poly,local_terms,scope,degree,index,span):
    if not _scope(poly).issubset(scope):return
    entries=[(tuple(e[i] for i in scope),Fraction(v)) for e,v in poly.items()]
    d=max(sum(e) for e,v in entries)
    if d>degree:return
    for shift in monomials(len(scope),degree-d):
        v={index[tuple(a+b for a,b in zip(e,shift))]:q for e,q in entries}
        span.add(v)


def _global_exp(local,scope,width):
    e=[0]*width
    for i,k in zip(scope,local):e[i]=k
    return tuple(e)


def discover(observations,*,degree=3,max_scope=3,max_charts=4096):
    """Discover local generators and rank certificates on observed rational rows.

    Full-rank charts are ruled out for the finite ansatz with a modular minor.
    The input is never fit against validation, forward or replication data.
    """
    rows=rational_rows(observations,minimum=4);width=len(rows[0])
    if type(degree) is not int or not 1<=degree<=4 or type(max_scope) is not int or not 1<=max_scope<=min(width,4):
        raise ValueError("degree/scope bounds")
    if type(max_charts) is not int or not 1<=max_charts<=10000:raise ValueError("chart cap")
    if len(rows)<comb(max_scope+degree,degree)+4:
        raise ValueError("insufficient observations for declared largest chart")
    count=sum(comb(width,k) for k in range(1,max_scope+1))
    if count>max_charts:raise ValueError("chart cap exceeded")
    # Only monomials whose support is admitted in some chart.
    terms=tuple(e for e in monomials(width,degree) if len(_scope((e,)))<=max_scope)
    if len(terms)*len(rows)>8_000_000:raise ValueError("lifted matrix cap")
    idx={e:i for i,e in enumerate(terms)}
    matrices={}
    for p in PRIMES:
        if any(q.denominator%p==0 for row in rows for q in row):continue
        matrices[p]=mod_lift(rows,terms,p)
        # Lazy fallback: a second good prime is used only if needed.
        break
    if not matrices:raise ValueError("all declared primes divide denominators")
    polynomials=[];charts=[];screen_cells=0;exact_solves=0;inherited_only=0
    for k in range(1,max_scope+1):
        lt=monomials(k,degree);li={e:j for j,e in enumerate(lt)}
        for scope in combinations(range(width),k):
            global_terms=tuple(_global_exp(e,scope,width) for e in lt)
            cols=[idx[e] for e in global_terms]
            # A full-degree span alone is insufficient: high-degree
            # cancellations can conceal a lower-degree generator. Preserve
            # the entire degree filtration, not just its top dimension.
            term_degrees=[sum(e) for e in lt]
            counts=[sum(v<=d for v in term_degrees) for d in range(1,degree+1)]
            spans=[Span() for _ in range(degree)]
            for poly in polynomials:
                for d,span in enumerate(spans,1):_multiples(poly,lt,scope,d,li,span)
            inherited=tuple(span.rank for span in spans);inherit=inherited[-1]
            chosen=None
            local_rows=tuple(tuple(r[i] for i in scope) for r in rows)
            screen=min(len(rows),2*len(lt)+4)
            for p in PRIMES:
                if p not in matrices:
                    if any(q.denominator%p==0 for row in rows for q in row):continue
                    matrices[p]=mod_lift(rows,terms,p)
                a=matrices[p]
                for nscreen in dict.fromkeys((screen,len(rows))):
                    z=a[:nscreen,cols];screen_cells+=int(z.size)
                    pr,pc=rank_minor(z,p)
                    nullities=tuple(c-sum(j<c for j in pc) for c in counts)
                    if any(a>b for a,b in zip(inherited,nullities)):raise ArithmeticError("invalid known relation rank")
                    if inherited==nullities:
                        if inherit:inherited_only+=1
                        chosen=(p,pr,pc,nscreen,[])
                        break
                    exact_solves+=1
                    kernel=_kernel(local_rows,lt,pr,pc)
                    if all(_vanishes(local_rows,lt,v) for v in kernel):
                        chosen=(p,pr,pc,nscreen,kernel);break
                if chosen is not None:break
            if chosen is None:raise ArithmeticError("unresolved rank: no exact certificate within declared primes")
            p,pr,pc,nscreen,kernel=chosen;new=[]
            for v in sorted(kernel,key=lambda v:(max(term_degrees[j] for j in v),len(v),tuple(v))):
                d=max(term_degrees[j] for j in v)
                if d==0:raise ArithmeticError("nonzero constant relation")
                residual=spans[d-1].reduce(v)
                if not residual:continue
                w=min((_primitive(v),_primitive(residual)),key=lambda a:(max(term_degrees[j] for j in a),len(a),sum(abs(b).bit_length() for b in a.values())))
                poly={global_terms[j]:q for j,q in w.items()}
                new.append(len(polynomials));polynomials.append(poly)
                for d0,span in enumerate(spans,1):_multiples(poly,lt,scope,d0,li,span)
            ranks=[sum(j<c for j in pc) for c in counts]
            nullities=[c-r for c,r in zip(counts,ranks)]
            if [span.rank for span in spans]!=nullities:
                raise ArithmeticError("incomplete graded chart kernel")
            charts.append(dict(scope=list(scope),prime=p,rank=len(pc),minor_rows=list(pr),minor_columns=list(pc),
                columns=len(lt),screen_rows=nscreen,inherited_rank=inherit,new_generators=new,
                graded_ranks=ranks,graded_nullities=nullities,graded_inherited_rank=list(inherited)))
    polynomial_records=[[[list(e),str(q)] for e,q in sorted(poly.items())] for poly in polynomials]
    return dict(schema="implicit-geometry-v2",width=width,degree=degree,max_scope=max_scope,
        observed_rows=len(rows),observations_sha256=data_digest(rows),generators=polynomial_records,
        charts=charts,resources=dict(charts=len(charts),screen_matrix_cells=screen_cells,
            lifted_terms=len(terms),exact_kernel_solves=exact_solves,inherited_only_charts=inherited_only,
            modular_fields=len(matrices)))
