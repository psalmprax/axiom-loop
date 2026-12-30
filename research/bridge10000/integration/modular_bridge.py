"""Exact bounded rational factor contractions by denominator clearing and CRT.
This is finite computational reconstruction, not absolute arithmetic geometry.
"""
from pathlib import Path
import sys,math,json,hashlib,itertools
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'bridge1000/engine'))
from representation_bridge import parse,oracle,Refused
def need(ok,msg):
    if not ok: raise Refused(msg)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def prime(p):
    return type(p) is int and 2<=p<=65521 and (p==2 or p%2 and all(p%d for d in range(3,math.isqrt(p)+1,2)))
def primes_for(bound):
    out=[];m=1
    for p in range(65521,30000,-2):
        if prime(p):
            out.append(p);m*=p
            if m>2*bound:return out
        if len(out)>=512:break
    raise Refused('bounded prime budget cannot prove unique reconstruction')
def compile_spec(spec):
    g=parse(spec);need(g.kind=='rational'and not g.normalize,'signed rational unnormalized graph required')
    d=1;fs=[];bound=math.prod(g.dims[x]for x in g.dims if x not in g.keep)
    for f in g.factors:
        e=math.lcm(*(v.denominator for v in f.values));vs=[int(v*e)for v in f.values]
        assert all(F(a,e)==v for a,v in zip(vs,f.values))
        d*=e;bound*=max(map(abs,vs),default=0);fs.append((f.scope,vs))
    return g,d,fs,bound
def states(scope,dims):return itertools.product(*(range(dims[v])for v in scope))
def offset(scope,e,dims):
    j=0
    for v in scope:j=j*dims[v]+e[v]
    return j
def residue_eliminate(g,fs,p):
    fs=list(fs);ops=0
    for v in g.dims:
        if v in g.keep:continue
        touched=[f for f in fs if v in f[0]];fs=[f for f in fs if v not in f[0]]
        axes=tuple(x for x in g.dims if x!=v and any(x in s for s,_ in touched));values=[]
        for a in states(axes,g.dims):
            e=dict(zip(axes,a));z=0
            for y in range(g.dims[v]):
                e[v]=y;k=1
                for s,t in touched:k=k*t[offset(s,e,g.dims)]%p;ops+=1
                z=(z+k)%p;ops+=1
            values.append(z)
        fs.append((axes,values))
    vals=[]
    for a in states(g.keep,g.dims):
        e=dict(zip(g.keep,a));z=1
        for s,t in fs:z=z*t[offset(s,e,g.dims)]%p;ops+=1
        vals.append(z)
    return vals,ops
def residue_direct(g,fs,p):
    """Independent full-assignment oracle, with independently computed strides."""
    dims=g.dims;axes=list(dims);vals=[0]*math.prod(dims[v]for v in g.keep)
    for a in itertools.product(*(range(dims[v])for v in axes)):
        state=dict(zip(axes,a))
        terms=[table[sum(state[v]*math.prod(dims[w]for w in scope[i+1:]) for i,v in enumerate(scope))]for scope,table in fs]
        idx=sum(state[v]*math.prod(dims[w]for w in g.keep[i+1:])for i,v in enumerate(g.keep))
        vals[idx]=(vals[idx]+math.prod(terms))%p
    return vals
def crt(rows,ps,bound):
    count=len(rows[0]);m=1;values=[0]*count
    for p,row in zip(ps,rows,strict=True):
        need(len(row)==count and all(type(r)is int and 0<=r<p for r in row),'invalid residue')
        q=pow(m,-1,p)
        values=[x+m*((r-x)*q%p) for x,r in zip(values,row)]
        m*=p
    need(m>2*bound,'insufficient combined modulus for unique signed reconstruction')
    a=[x-m if 2*x>m else x for x in values]
    need(all(abs(x)<=bound for x in a),'reconstructed numerator violates certified bound')
    return a,m
def certify(spec,ps=None):
    g,d,fs,B=compile_spec(spec);ps=primes_for(B) if ps is None else list(ps)
    need(1<=len(ps)<=512 and len(set(ps))==len(ps)and all(prime(p)for p in ps),'distinct supported primes required')
    need(math.prod(ps)>2*B,'insufficient combined modulus for unique signed reconstruction')
    rows=[];cost=0
    for p in ps:
        r,n=residue_eliminate(g,fs,p)
        need(r==residue_direct(g,fs,p),'independent modular enumeration disagreement')
        rows.append(r);cost+=n
    a,m=crt(rows,ps,B);values=[str(F(x,d))for x in a];output=dict(semiring='rational',axes=list(g.keep),shape=[g.dims[x]for x in g.keep],values=values,normalized=False)
    need(output==oracle(spec),'independent exact rational oracle disagreement')
    c={'schema':'bounded-crt-rational-bridge/v1','spec_sha256':digest(spec),'denominator':d,'numerator_bound':B,'primes':ps,'combined_modulus':m,'residues':rows,'numerators':a,'output':output,'modular_arithmetic_ops':cost,'independent_oracle_sha256':digest(output)}
    c['certificate_sha256']=digest(c);return c
def verify(spec,c):
    try:return certify(spec,c['primes'])==c
    except (Refused,ValueError,TypeError,KeyError,AttributeError,OverflowError):return False
