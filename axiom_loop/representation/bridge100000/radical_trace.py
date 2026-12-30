"""Proof-carrying bounded-local exact Q(sqrt2,i) contraction.
Builder uses four-coefficient scalar products. Independent checker uses
faithful 2x2 Q(i) matrix multiplication for every local bucket; no global enumeration.
"""
import json,itertools,math,hashlib
from fractions import Fraction as F
from .radical_bridge import scalar,enc,add,mul,Z,ONE,matrix,unmatrix,ob
MAX_LOCAL=4096
MAX_WORK=200000
def need(k,m):
    if not k:raise ob.Refused(m)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def decode(s):
    need(type(s)is dict and set(s)=={'field','variables','factors','keep'}and s['field']=='Q(sqrt2,i)','typed radical graph required')
    d=s['variables'];need(type(d)is dict and len(d)<=256 and all(type(v)is str and v and type(n)is int and 1<=n<=16 for v,n in d.items()),'variable size bound')
    keep=s['keep'];need(type(keep)is list and len(set(keep))==len(keep)and all(v in d for v in keep),'invalid keep')
    fs=s['factors'];need(type(fs)is list and len(fs)<=1024,'factor bound')
    factors=[]
    for f in fs:
        need(type(f)is dict and set(f)=={'scope','values'},'malformed factor')
        scope=f['scope'];need(type(scope)is list and len(set(scope))==len(scope) and all(v in d for v in scope),'invalid scope')
        need(type(f['values'])is list and len(f['values'])==math.prod(d[v]for v in scope)<=MAX_LOCAL,'factor size bound')
        factors.append((tuple(scope),tuple(scalar(x)for x in f['values'])))
    return d,tuple(keep),factors
def coords(s,d):return itertools.product(*(range(d[v])for v in s))
def idx(s,env,d):
    k=0
    for v in s:k=k*d[v]+env[v]
    return k
def greedy(d,keep,fs):
    todo=set(d)-set(keep);scopes=[set(x)for x,_ in fs];out=[]
    while todo:
        def score(v):
            u=set().union(*(s for s in scopes if v in s))|{v}
            return math.prod(d[x]for x in u),len(u),v
        v=min(todo,key=score);u=set().union(*(s for s in scopes if v in s))-{v}
        scopes=[s for s in scopes if v not in s]+[u];out.append(v);todo.remove(v)
    return out
def local(d,fs,axes,v,independent=False):
    size=math.prod(d[x]for x in axes)*(d[v]if v is not None else 1);need(size<=MAX_LOCAL,'local assignment cap exceeded')
    vals=[]
    A=ob.Algebra('Q(i)',2) if independent else None
    def asmat(x):
        m=matrix(x);return tuple(tuple(map(F,y))for row in m for y in row)
    def back(x):return unmatrix(A.enc(x))
    for a in coords(axes,d):
        env=dict(zip(axes,a));z=A.zero if independent else Z
        for x in range(d[v])if v is not None else (None,):
            if v is not None:env[v]=x
            t=A.identity if independent else ONE
            for scope,data in fs:
                # separate explicit stride on checker route
                i=sum(env[w]*math.prod(d[u]for u in scope[j+1:]) for j,w in enumerate(scope))if independent else idx(scope,env,d)
                t=A.mul(t,asmat(data[i]))if independent else mul(t,data[i])
            z=A.add(z,t)if independent else add(z,t)
        vals.append(back(z)if independent else z)
    return tuple(vals),size*(len(fs)+1)
def value_table(axes,vals):return {'scope':list(axes),'values':[enc(z)for z in vals]}
def build(s,independent=False,order=None):
    d,keep,fs=decode(s);order=greedy(d,keep,fs)if order is None else list(order);need(len(order)==len(set(order))and set(order)==set(d)-set(keep),'invalid elimination order')
    active={str(i):f for i,f in enumerate(fs)};trace=[];work=0;peak=1
    for i,v in enumerate(order):
        bucket=[k for k,f in active.items()if v in f[0]];touched=[active.pop(k)for k in bucket];axes=tuple(x for x in d if x!=v and any(x in s for s,_ in touched))
        vals,cost=local(d,touched,axes,v,independent);work+=cost;need(work<=MAX_WORK,'total proof work cap')
        new=str(len(fs)+i);active[new]=(axes,vals);peak=max(peak,math.prod(d[x]for x in axes)*d[v])
        trace.append({'eliminate':v,'bucket':bucket,'result_id':new,'table':value_table(axes,vals)})
    vals,cost=local(d,list(active.values()),keep,None,independent);work+=cost;need(work<=MAX_WORK,'total proof work cap')
    out={'field':'Q(sqrt2,i)','axes':list(keep),'shape':[d[v]for v in keep],'values':[enc(v)for v in vals]}
    c={'schema':'local-radical-trace/v1','spec_sha256':digest(s),'order':order,'trace':trace,'output':out,'local_scalar_ops':work,'maximum_local_assignments':max(peak,math.prod(d[v]for v in keep))}
    c['certificate_sha256']=digest(c);return c
def certify_trace(s,order=None):
    r=build(s,False,order);need(verify_trace(s,r),'independent local matrix trace disagrees');return r
def verify_trace(s,c):
    try:return c==build(s,True,c['order'])
    except (ob.Refused,TypeError,KeyError,ValueError,IndexError):return False
