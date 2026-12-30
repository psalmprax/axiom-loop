"""Finite exact semiring contraction and certified chart transport.
No claim of a universal geometry, an absolute shtuka theorem, or asymptotic advantage.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from math import prod
from collections import Counter
import hashlib,json,re
from typing import Any

DOMAINS=('boolean','counting','probability','rational','amplitude','minplus')
MAX_ASSIGNMENTS=200000
MAX_FACTORS=128
class Refused(ValueError): pass

def need(ok,msg):
    if not ok: raise Refused(msg)
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def fraction(x):
    if type(x) is int:return Fraction(x)
    need(type(x) is str and len(x)<=128 and re.fullmatch(r'[+-]?\d+(?:/[1-9]\d*)?',x) is not None,'exact rational required (no floats)')
    return Fraction(x)
def scalar(kind,x):
    if kind=='boolean':need(type(x) is bool,'Boolean scalar required');return x
    if kind=='counting':need(type(x)is int and x>=0,'nonnegative integer count required');return x
    if kind in ('probability','rational'):
        f=fraction(x)
        if kind=='probability':need(0<=f<=1,'probability factors must be in [0,1]')
        return f
    if kind=='amplitude':need(isinstance(x,list)and len(x)==2,'Q(i) scalar [real,imag] required');return fraction(x[0]),fraction(x[1])
    if kind=='minplus':return None if x=='inf' else fraction(x)
    raise Refused('unknown semiring')
def fstr(x):return str(x.numerator)if x.denominator==1 else f'{x.numerator}/{x.denominator}'
def emit(k,x):
    if k in ('boolean','counting'):return x
    if k=='amplitude':return [fstr(x[0]),fstr(x[1])]
    if k=='minplus'and x is None:return 'inf'
    return fstr(x)
class Ring:
    def __init__(self,k):
        self.k=k
        self.zero={'boolean':False,'counting':0,'probability':Fraction(0),'rational':Fraction(0),'amplitude':(Fraction(0),Fraction(0)),'minplus':None}[k]
        self.one={'boolean':True,'counting':1,'probability':Fraction(1),'rational':Fraction(1),'amplitude':(Fraction(1),Fraction(0)),'minplus':Fraction(0)}[k]
    def add(self,a,b):
        if self.k=='boolean':return a or b
        if self.k=='minplus':return b if a is None else a if b is None else min(a,b)
        if self.k=='amplitude':return a[0]+b[0],a[1]+b[1]
        return a+b
    def mul(self,a,b):
        if self.k=='boolean':return a and b
        if self.k=='minplus':return None if a is None or b is None else a+b
        if self.k=='amplitude':return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]
        return a*b

@dataclass(frozen=True)
class Factor:
    scope:tuple
    values:tuple
@dataclass(frozen=True)
class Graph:
    kind:str
    dims:dict
    factors:tuple
    keep:tuple
    normalize:bool

def parse(spec):
    need(type(spec)is dict and set(spec)<= {'semiring','variables','factors','keep','normalize'},'invalid graph keys')
    k=spec.get('semiring')
    need(k in DOMAINS,'unknown semiring')
    dims=spec.get('variables')
    need(type(dims)is dict and all(type(v)is str and bool(v) and type(n)is int and 1<=n<=64 for v,n in dims.items()),'invalid variables/domain cardinalities')
    need(len(dims)<=32 and prod(dims.values())<=MAX_ASSIGNMENTS,'bounded complete oracle resource limit')
    keep=spec.get('keep',[])
    need(type(keep)is list and all(type(v)is str and v in dims for v in keep)and len(set(keep))==len(keep),'invalid output axes')
    norm=spec.get('normalize',False)
    need(type(norm)is bool and (not norm or k=='probability'),'normalization only permitted for probability')
    fs=spec.get('factors')
    need(type(fs)is list and len(fs)<=MAX_FACTORS,'factor list required or limit exceeded')
    factors=[]
    for f in fs:
        need(type(f)is dict and set(f)=={'scope','values'},'invalid factor')
        s=f['scope'];vals=f['values']
        need(type(s)is list and all(type(v)is str and v in dims for v in s)and len(set(s))==len(s),'invalid factor axes')
        need(type(vals)is list and len(vals)==prod(dims[v]for v in s),'factor shape mismatch')
        factors.append(Factor(tuple(s),tuple(scalar(k,x)for x in vals)))
    return Graph(k,dict(dims),tuple(factors),tuple(keep),norm)

def assignments(scope,dims):return product(*(range(dims[v])for v in scope))
def offset(scope,env,dims):
    j=0
    for v in scope:j=j*dims[v]+env[v]
    return j
def norm_result(g,vals):
    if g.normalize:
        z=sum(vals)
        need(z>0,'probability normalization has zero partition')
        return [v/z for v in vals]
    return vals
def output(g,vals):
    return {'semiring':g.kind,'axes':list(g.keep),'shape':[g.dims[v]for v in g.keep],'values':[emit(g.kind,v)for v in vals],'normalized':g.normalize}
def table_digest(g,f):return digest({'scope':f.scope,'values':[emit(g.kind,v)for v in f.values]})

def evaluate(spec,order=None):
    """Exact typed elimination. Returns output, factor-elimination trace and operation accounting."""
    g=parse(spec);ring=Ring(g.kind);remaining=[v for v in g.dims if v not in g.keep]
    if order is None:order=remaining
    need(isinstance(order,(list,tuple)) and all(type(v)is str for v in order)and len(order)==len(remaining)and set(order)==set(remaining),'elimination order must cover eliminated axes exactly')
    ops=Counter();trace=[];fs=list(g.factors)
    def at(f,e):return f.values[offset(f.scope,e,g.dims)]
    def contract(factors,axes,elim=None):
        vals=[]
        for a in assignments(axes,g.dims):
            e=dict(zip(axes,a));many=[]
            for x in range(g.dims[elim])if elim is not None else (None,):
                if elim is not None:e[elim]=x
                p=ring.one
                for f in factors:
                    p=ring.mul(p,at(f,e));ops['multiply']+=1
                many.append(p)
            acc=ring.zero
            for p in many:acc=ring.add(acc,p);ops['add']+=1
            vals.append(acc)
        return Factor(tuple(axes),tuple(vals))
    for v in order:
        touched=[f for f in fs if v in f.scope];fs=[f for f in fs if v not in f.scope]
        # An isolated eliminated axis contributes cardinality under the selected semiring.
        axes=[x for x in g.dims if x!=v and any(x in f.scope for f in touched)]
        new=contract(touched,axes,v);fs.append(new)
        trace.append({'eliminate':v,'input_factor_digests':[table_digest(g,x)for x in touched],'output_factor_digest':table_digest(g,new),'output_scope':axes,'table_entries':len(new.values)})
    final=contract(fs,list(g.keep));vals=norm_result(g,list(final.values))
    return {'output':output(g,vals),'order':list(order),'trace':trace,'operations':dict(ops),'final_factor_digest':table_digest(g,final)}

def oracle(spec):
    """Independent enumeration: no intermediate factor tables; aggregate full assignment terms."""
    g=parse(spec);buckets=[[]for _ in range(prod(g.dims[v]for v in g.keep))]
    # independent direct axis-stride addressing and direct per-term arithmetic
    axes=tuple(g.dims)
    for a in product(*(range(g.dims[v])for v in axes)):
        state=dict(zip(axes,a));terms=[]
        for f in g.factors:
            idx=sum(state[v]*prod(g.dims[w]for w in f.scope[i+1:])for i,v in enumerate(f.scope))
            terms.append(f.values[idx])
        k=g.kind
        if k=='boolean':z=all(terms)
        elif k in ('counting','rational','probability'):z=prod(terms)
        elif k=='minplus':z=None if any(x is None for x in terms)else sum(terms,Fraction(0))
        else:
            re,im=Fraction(1),Fraction(0)
            for x,y in terms:re,im=re*x-im*y,re*y+im*x
            z=(re,im)
        idx=sum(state[v]*prod(g.dims[w]for w in g.keep[i+1:])for i,v in enumerate(g.keep));buckets[idx].append(z)
    vals=[]
    for terms in buckets:
        if g.kind=='boolean':v=any(terms)
        elif g.kind=='minplus':v=min((x for x in terms if x is not None),default=None)
        elif g.kind=='amplitude':v=(sum(x[0]for x in terms),sum(x[1]for x in terms))
        else:v=sum(terms)
        vals.append(v)
    # Ensure fraction outputs on empty factor graph and integer product of zero factors.
    if g.kind in ('rational','probability','minplus'):
        vals=[None if x is None else Fraction(x)for x in vals]
    elif g.kind=='amplitude':vals=[(Fraction(x),Fraction(y))for x,y in vals]
    if g.normalize:
        partition=sum(vals,Fraction(0));need(partition!=0,'probability normalization has zero partition')
        vals=[x/partition for x in vals]
    return output(g,vals)

def certify(spec,order=None):
    result=evaluate(spec,order);ind=oracle(spec)
    need(result['output']==ind,'independent brute-force oracle disagreement')
    return {'schema':'finite-semiring-bridge/v1','spec_sha256':digest(spec),'independent_oracle_sha256':digest(ind),**result}
def verify(spec,cert):
    try:
        need(type(cert)is dict and cert.get('schema')=='finite-semiring-bridge/v1','invalid certificate')
        return certify(spec,cert.get('order'))==cert
    except (Refused,TypeError,KeyError,ValueError):return False

def optimize(spec):
    """Choose one of two finite elimination orders only after exact independent verification."""
    g=parse(spec);remaining=[v for v in g.dims if v not in g.keep]
    scopes=[set(f.scope)for f in g.factors];greedy=[];todo=set(remaining)
    while todo:
        def score(v):
            u=set().union(*(s for s in scopes if v in s));return prod(g.dims[x]for x in u),len(u),v
        v=min(todo,key=score);t=[s for s in scopes if v in s];scopes=[s for s in scopes if v not in s]
        scopes.append(set().union(*t)-{v});greedy.append(v);todo.remove(v)
    a=certify(spec,remaining);b=certify(spec,greedy)
    need(a['output']==b['output'],'optimization failed equality')
    costs=[sum(x['operations'].values())for x in (a,b)];best=b if costs[1]<costs[0]else a
    return {'certificate':best,'baseline_operations':costs[0],'proposal_operations':costs[1],'admitted':costs[1]<costs[0],'saved_operations':costs[0]-min(costs)}

def transport(spec,rename=None,state_permutations=None,axis_orders=None):
    """Reindex variables, state labels and factor axes. State permutations map old→new."""
    g=parse(spec);rename={}if rename is None else rename;state_permutations={}if state_permutations is None else state_permutations;axis_orders={}if axis_orders is None else axis_orders
    need(type(rename)is dict and set(rename)<=set(g.dims)and all(type(x)is str and x for x in rename.values()),'invalid variable rename')
    names={v:rename.get(v,v)for v in g.dims};need(len(set(names.values()))==len(names),'nonbijective variable chart')
    need(type(state_permutations)is dict and set(state_permutations)<=set(g.dims),'unknown state chart axis')
    perms={}
    for v,n in g.dims.items():
        p=state_permutations.get(v,list(range(n)));need(type(p)is list and all(type(x)is int for x in p)and sorted(p)==list(range(n)),'nonbijective state chart');perms[v]=p
    need(type(axis_orders)is dict and all(type(i)is int and 0<=i<len(g.factors)for i in axis_orders),'unknown factor index')
    fs=[]
    for i,f in enumerate(g.factors):
        axes=axis_orders.get(i,list(f.scope));need(type(axes)is list and all(type(v)is str for v in axes)and len(axes)==len(f.scope)and set(axes)==set(f.scope),'nonbijective factor-axis chart')
        vals=[None]*len(f.values)
        for j,a in enumerate(assignments(f.scope,g.dims)):
            e=dict(zip(f.scope,a));new={v:perms[v][x]for v,x in e.items()};vals[offset(axes,new,g.dims)]=emit(g.kind,f.values[j])
        fs.append({'scope':[names[v]for v in axes],'values':vals})
    return {'semiring':g.kind,'variables':{names[v]:n for v,n in g.dims.items()},'factors':fs,'keep':[names[v]for v in g.keep],'normalize':g.normalize}

def transport_certificate(spec,rename=None,state_permutations=None,axis_orders=None):
    chart=transport(spec,rename,state_permutations,axis_orders);a=certify(spec);b=certify(chart)
    g=parse(spec);perms=state_permutations or {}
    vals=[]
    for x in assignments(g.keep,g.dims):
        e={v:perms.get(v,list(range(g.dims[v])))[s]for v,s in zip(g.keep,x)}
        vals.append(b['output']['values'][offset(g.keep,e,g.dims)])
    need(vals==a['output']['values'],'chart output pullback mismatch')
    return {'source':a,'target':b,'transported_spec':chart,'pullback_values':vals,'exact':True}

def born_probability(amplitude_output,normalize=True):
    """Only apply Born rule after coherent amplitude contraction."""
    need(amplitude_output.get('semiring')=='amplitude','amplitude output required')
    weights=[x*x+y*y for x,y in (scalar('amplitude',a)for a in amplitude_output['values'])]
    z=sum(weights);need(type(normalize)is bool,'normalize bool required')
    if normalize:need(z>0,'zero amplitude norm');weights=[x/z for x in weights]
    return {'axes':amplitude_output['axes'],'shape':amplitude_output['shape'],'values':[fstr(x)for x in weights],'normalized':normalize}
