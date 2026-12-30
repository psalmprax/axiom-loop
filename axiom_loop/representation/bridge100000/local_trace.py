"""Finite six-semiring local proof replay, independent of global assignment enumeration."""
from fractions import Fraction as F
from dataclasses import dataclass
from itertools import product
from math import prod
from collections import Counter
import json,hashlib,re
DOMAINS=('boolean','counting','probability','rational','amplitude','minplus')
HARD_LOCAL=4096
MAX_LOCAL_WORK=2_000_000
MAX_VARS=256
MAX_FACTORS=1024
DIRECT_LIMIT=8192
MAX_SCALAR_BITS=4096
class Refused(ValueError):pass
def need(test,msg):
    if not test:raise Refused(msg)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def fraction(x):
    if type(x)is int:need(x.bit_length()<=MAX_SCALAR_BITS,'integer scalar resource cap');return F(x)
    need(type(x)is str and len(x)<=256 and re.fullmatch(r'[+-]?\d+(?:/[1-9]\d*)?',x) is not None,'exact rational required (no floats)')
    return F(x)
def scalar(k,x,input_factor=False):
    if k=='boolean':need(type(x)is bool,'Boolean value required');return x
    if k=='counting':need(type(x)is int and x>=0,'nonnegative count required');need(x.bit_length()<=MAX_SCALAR_BITS,'integer scalar resource cap');return x
    if k=='minplus':return None if x=='inf' else fraction(x)
    if k=='amplitude':need(type(x)is list and len(x)==2,'Q(i) pair required');return fraction(x[0]),fraction(x[1])
    v=fraction(x)
    if k=='probability':need(v>=0 and (not input_factor or v<=1),'invalid probability potential')
    return v
def scalar_bound(k,x):
    seq=x if k=='amplitude'else (x,)
    for y in seq:
        if isinstance(y,F):need(y.numerator.bit_length()<=MAX_SCALAR_BITS and y.denominator.bit_length()<=MAX_SCALAR_BITS,'exact scalar size cap exceeded')
        elif type(y)is int:need(y.bit_length()<=MAX_SCALAR_BITS,'exact scalar size cap exceeded')
    return x
def emit(k,x):
    scalar_bound(k,x)
    if k in ('boolean','counting'):return x
    if k=='amplitude':return [str(x[0]),str(x[1])]
    if k=='minplus'and x is None:return 'inf'
    return str(x)
class Ring:
    def __init__(self,k):
        self.k=k
        self.zero={'boolean':False,'counting':0,'probability':F(0),'rational':F(0),'amplitude':(F(0),F(0)),'minplus':None}[k]
        self.one={'boolean':True,'counting':1,'probability':F(1),'rational':F(1),'amplitude':(F(1),F(0)),'minplus':F(0)}[k]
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
class Factor:scope:tuple;values:tuple
@dataclass(frozen=True)
class Graph:kind:str;dims:dict;factors:tuple;keep:tuple;normalize:bool

def parse(spec):
    need(type(spec)is dict and set(spec)<= {'semiring','variables','factors','keep','normalize'},'invalid graph keys')
    k=spec.get('semiring');need(k in DOMAINS,'unknown semiring')
    d=spec.get('variables');need(type(d)is dict and len(d)<=MAX_VARS and all(type(v)is str and v and type(n)is int and 1<=n<=16 for v,n in d.items()),'invalid variables/domain cardinalities')
    # Deterministic sorted axes avoid relying on JSON dictionary insertion order.
    d={v:d[v]for v in sorted(d)}
    keep=spec.get('keep',[]);need(type(keep)is list and all(type(v)is str and v in d for v in keep)and len(set(keep))==len(keep),'invalid output axes')
    norm=spec.get('normalize',False);need(type(norm)is bool and (not norm or k=='probability'),'normalization only for probability')
    fs=spec.get('factors');need(type(fs)is list and len(fs)<=MAX_FACTORS,'factor list or limit')
    factors=[]
    for f in fs:
        need(type(f)is dict and set(f)=={'scope','values'},'invalid factor')
        s=f['scope'];vals=f['values'];need(type(s)is list and all(type(v)is str and v in d for v in s)and len(set(s))==len(s),'invalid factor axes')
        n=prod(d[v]for v in s);need(n<=HARD_LOCAL and type(vals)is list and len(vals)==n,'factor shape or local limit')
        factors.append(Factor(tuple(s),tuple(scalar(k,v,True)for v in vals)))
    return Graph(k,d,tuple(factors),tuple(keep),norm)
def assignment(scope,d):return product(*(range(d[v])for v in scope))
def offset(scope,env,d):
    q=0
    for v in scope:q=q*d[v]+env[v]
    return q
def foutput(g,vals):
    return {'semiring':g.kind,'axes':list(g.keep),'shape':[g.dims[v]for v in g.keep],'values':[emit(g.kind,v)for v in vals],'normalized':g.normalize}
def table(k,f):return {'scope':list(f.scope),'values':[emit(k,v)for v in f.values]}
def check_cap(cap):need(type(cap)is int and 1<=cap<=HARD_LOCAL,'invalid local assignment cap')
def plan_order(g,order):
    rest=[v for v in g.dims if v not in g.keep];o=rest if order is None else order
    need(isinstance(o,(list,tuple))and all(type(v)is str for v in o)and set(o)==set(rest)and len(o)==len(rest),'elimination order must cover hidden axes exactly')
    return list(o)
def greedy_order(spec):
    g=parse(spec);todo=set(g.dims)-set(g.keep);scopes=[set(f.scope)for f in g.factors];out=[]
    while todo:
        def score(v):
            u=set().union(*(s for s in scopes if v in s))|{v}
            return prod(g.dims[x]for x in u),len(u),v
        v=min(todo,key=score);t=[s for s in scopes if v in s];scopes=[s for s in scopes if v not in s];scopes.append(set().union(*t)-{v});todo.remove(v);out.append(v)
    return out

def build_certificate(spec,order=None,local_cap=HARD_LOCAL):
    g=parse(spec);R=Ring(g.kind);check_cap(local_cap);order=plan_order(g,order);live={i:f for i,f in enumerate(g.factors)};steps=[];work=0;peak=1;cost=Counter(add=0,multiply=0)
    def contract(factors,axes,v=None):
        nonlocal work,peak
        size=prod(g.dims[x]for x in axes)*(g.dims[v]if v is not None else 1);need(size<=local_cap,'induced local assignment cap exceeded')
        work+=size*(len(factors)+1);need(work<=MAX_LOCAL_WORK,'total local work cap exceeded');peak=max(peak,size)
        vals=[]
        for a in assignment(axes,g.dims):
            e=dict(zip(axes,a));s=R.zero
            for z in range(g.dims[v])if v is not None else (None,):
                if v is not None:e[v]=z
                p=R.one
                for f in factors:p=scalar_bound(g.kind,R.mul(p,f.values[offset(f.scope,e,g.dims)]));cost['multiply']+=1
                s=scalar_bound(g.kind,R.add(s,p));cost['add']+=1
            vals.append(s)
        return Factor(tuple(axes),tuple(vals)),size
    for j,v in enumerate(order):
        take=sorted(i for i,f in live.items()if v in f.scope);fs=[live.pop(i)for i in take]
        axes=[x for x in g.dims if x!=v and any(x in f.scope for f in fs)]
        new,size=contract(fs,axes,v);idx=len(g.factors)+j;live[idx]=new
        steps.append({'eliminate':v,'take':take,'give':idx,'table':table(g.kind,new),'local_assignments':size})
    take=sorted(live);result,size=contract([live[i]for i in take],list(g.keep))
    vals=list(result.values)
    if g.normalize:
        z=sum(vals);need(z>0,'probability zero partition');vals=[x/z for x in vals]
    return {'schema':'finite-local-semiring/v1','spec_sha256':digest(spec),'order':order,'local_cap':local_cap,'steps':steps,'final_take':take,'raw_final_table':table(g.kind,result),'final_local_assignments':size,'output':foutput(g,vals),'peak_local_assignments':peak,'total_local_work':work,'operations':dict(cost)}

# Independent checker: dense stride addressing, direct product/aggregation using separate code.
def aggregate(k,terms):
    if k=='boolean':return any(terms)
    if k=='minplus':return min((x for x in terms if x is not None),default=None)
    if k=='amplitude':return sum((x[0]for x in terms),F(0)),sum((x[1]for x in terms),F(0))
    return sum(terms,F(0))if k in ('probability','rational')else sum(terms)
def term_product(k,terms):
    if k=='boolean':return all(terms)
    if k=='minplus':return None if any(x is None for x in terms)else sum(terms,F(0))
    if k=='amplitude':
        re,im=F(1),F(0)
        for a,b in terms:re,im=re*a-im*b,re*b+im*a
        return re,im
    return prod(terms,start=F(1))if k in ('probability','rational')else prod(terms)
def independent_contract(g,fs,axes,v):
    # Enumerate only the local bucket union, not the full graph.
    allaxes=tuple(axes)+((v,)if v is not None else ())
    positions={x:i for i,x in enumerate(allaxes)};d=g.dims
    maps=[[(positions[x],prod(d[y]for y in f.scope[j+1:]))for j,x in enumerate(f.scope)]for f in fs]
    buckets=[[]for _ in range(prod(d[x]for x in axes))]
    for a in product(*(range(d[x])for x in allaxes)):
        values=[f.values[sum(a[i]*stride for i,stride in m)]for f,m in zip(fs,maps)]
        outidx=sum(a[i]*prod(d[y]for y in axes[i+1:])for i in range(len(axes)))
        buckets[outidx].append(term_product(g.kind,values))
    return tuple(aggregate(g.kind,z)for z in buckets)
def verify_certificate(spec,c,local_cap=HARD_LOCAL):
    try:
        g=parse(spec);check_cap(local_cap)
        need(type(c)is dict and set(c)=={'schema','spec_sha256','order','local_cap','steps','final_take','raw_final_table','final_local_assignments','output','peak_local_assignments','total_local_work','operations'} and c.get('schema')=='finite-local-semiring/v1'and c.get('spec_sha256')==digest(spec),'certificate/input mismatch')
        cap=c.get('local_cap');check_cap(cap);need(cap<=local_cap,'certificate exceeds verifier local policy')
        order=plan_order(g,c.get('order'));steps=c.get('steps');need(type(steps)is list and len(steps)==len(order),'wrong trace length')
        live={i:f for i,f in enumerate(g.factors)};work=0;peak=1;cost=Counter(add=0,multiply=0)
        def local(fs,axes,v,claimed,size_claim):
            nonlocal work,peak
            size=prod(g.dims[x]for x in axes)*(g.dims[v]if v is not None else 1)
            need(size<=cap and type(size_claim)is int and size==size_claim,'local assignment count/policy mismatch')
            work+=size*(len(fs)+1);need(work<=MAX_LOCAL_WORK,'total local work cap exceeded');peak=max(peak,size)
            cost['multiply']+=size*len(fs);cost['add']+=size
            need(type(claimed)is dict and set(claimed)=={'scope','values'} and claimed['scope']==axes and type(claimed['values'])is list and len(claimed['values'])==prod(g.dims[x]for x in axes),'local table scope/shape mismatch')
            vals=independent_contract(g,fs,axes,v);expected=[emit(g.kind,x)for x in vals]
            need(claimed['values']==expected,'local table coefficient mismatch')
            # Canonical output is required; bool/int accidental equality not accepted.
            need(digest(claimed['values'])==digest(expected),'local table typed encoding mismatch')
            return Factor(tuple(axes),vals)
        for j,(v,step)in enumerate(zip(order,steps)):
            need(type(step)is dict and set(step)=={'eliminate','take','give','table','local_assignments'}and step['eliminate']==v,'trace step/order mismatch')
            take=sorted(i for i,f in live.items()if v in f.scope)
            need(type(step['take'])is list and all(type(i)is int for i in step['take'])and step['take']==take,'incomplete or extraneous bucket')
            idx=len(g.factors)+j;need(type(step['give'])is int and step['give']==idx and idx not in live,'nonfresh factor id')
            fs=[live.pop(i)for i in take];axes=[x for x in g.dims if x!=v and any(x in f.scope for f in fs)]
            live[idx]=local(fs,axes,v,step['table'],step['local_assignments'])
        take=sorted(live);need(type(c.get('final_take'))is list and all(type(i)is int for i in c['final_take'])and c['final_take']==take,'final live factors incomplete')
        need(all(set(f.scope)<=set(g.keep)for f in live.values()),'hidden variable survives')
        result=local([live[i]for i in take],list(g.keep),None,c.get('raw_final_table'),c.get('final_local_assignments'))
        vals=list(result.values)
        if g.normalize:
            z=sum(vals,F(0));need(z>0,'zero partition');vals=[x/z for x in vals]
        expected=foutput(g,vals)
        need(c.get('output')==expected and digest(c.get('output'))==digest(expected),'output/normalization mismatch')
        need(type(c.get('peak_local_assignments'))is int and c['peak_local_assignments']==peak and type(c.get('total_local_work'))is int and c['total_local_work']==work and type(c.get('operations'))is dict and all(type(v)is int for v in c['operations'].values())and c['operations']==dict(cost),'cost/peak accounting mismatch')
        return True
    except (Refused,TypeError,KeyError,ValueError,OverflowError,ZeroDivisionError):return False

def certify(spec,order=None,local_cap=HARD_LOCAL):
    c=build_certificate(spec,order,local_cap);need(verify_certificate(spec,c,local_cap),'independent local proof failed');return c
def direct_oracle(spec):
    g=parse(spec);need(prod(g.dims.values())<=DIRECT_LIMIT,'global enumeration inadmissible')
    # Retain exact original factor order (commutative products nevertheless).
    axes=list(g.keep);hidden=[v for v in g.dims if v not in g.keep];allaxes=axes+hidden
    pos={x:i for i,x in enumerate(allaxes)};d=g.dims;fs=g.factors
    maps=[[(pos[x],prod(d[y]for y in f.scope[j+1:]))for j,x in enumerate(f.scope)]for f in fs]
    buckets=[[]for _ in range(prod(d[x]for x in axes))]
    for a in product(*(range(d[x])for x in allaxes)):
        terms=[f.values[sum(a[i]*s for i,s in m)]for f,m in zip(fs,maps)]
        idx=sum(a[i]*prod(d[y]for y in axes[i+1:])for i in range(len(axes)));buckets[idx].append(term_product(g.kind,terms))
    vals=[aggregate(g.kind,z)for z in buckets]
    if g.normalize:
        z=sum(vals,F(0));need(z>0,'zero partition');vals=[x/z for x in vals]
    return foutput(g,vals)
