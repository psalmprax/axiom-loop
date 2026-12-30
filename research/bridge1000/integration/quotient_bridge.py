"""Finite typed observational quotient: exact congruence refinement, not arbitrary geometry discovery."""
from itertools import product
import json, hashlib

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def validate(s):
    if set(s)!={'states','observations','operations'} or type(s['states']) is not int or not 1<=s['states']<=32: raise ValueError('state contract')
    n=s['states'];obs=s['observations'];ops=s['operations']
    if not isinstance(obs,list) or len(obs)!=n or not isinstance(ops,list) or not ops:raise ValueError('observation/operation contract')
    for op in ops:
        if set(op)!={'name','arity','table'} or type(op['arity']) is not int or not 1<=op['arity']<=2:raise ValueError('operation arity')
        if len(op['table'])!=n**op['arity'] or any(type(x) is not int or not 0<=x<n for x in op['table']):raise ValueError('operation closure')
    if len({op['name'] for op in ops})!=len(ops):raise ValueError('duplicate operator')
    canonical(obs)
    return n

def partition(keys):
    ids={};out=[]
    for k in keys:
        k=canonical(k)
        if k not in ids:ids[k]=len(ids)
        out.append(ids[k])
    return out

def apply(op,args,n):
    i=0
    for a in args:i=i*n+a
    return op['table'][i]

def signatures(s,part):
    n=s['states'];keys=[]
    for x in range(n):
        sig=[part[x]]
        for op in s['operations']:
            k=op['arity']
            for slot in range(k):
                for rest in product(range(n),repeat=k-1):
                    a=list(rest);a.insert(slot,x)
                    sig.append(part[apply(op,a,n)])
        keys.append(sig)
    return partition(keys)

def quotient(s):
    n=validate(s);p=partition(s['observations']);chain=[p]
    for _ in range(n):
        q=signatures(s,p)
        if q==p:break
        assert max(q)>max(p);p=q;chain.append(p)
    else: raise AssertionError('refinement failed')
    reps=[p.index(c) for c in range(max(p)+1)];d=len(reps)
    operations=[]
    for op in s['operations']:
        table=[p[apply(op,[reps[i] for i in args],n)] for args in product(range(d),repeat=op['arity'])]
        operations.append(dict(name=op['name'],arity=op['arity'],table=table))
    q={'states':d,'observations':[s['observations'][i] for i in reps],'operations':operations}
    receipt={'input_sha256':digest(s),'projection':p,'chain':chain,'quotient':q,'saved_states':n-d,'scope':'observational quotient; original representative not reconstructible in general'}
    receipt['certificate_sha256']=digest(receipt)
    if not verify(s,receipt):raise AssertionError('certificate failed')
    return receipt

def _verify(s,r):
    n=validate(s);c=dict(r);h=c.pop('certificate_sha256',None)
    if h!=digest(c) or c['input_sha256']!=digest(s):return False
    p=c['projection'];q=c['quotient'];d=validate(q)
    if len(p)!=n or sorted(set(p))!=list(range(d)) or c['saved_states']!=n-d:return False
    if any(s['observations'][i]!=q['observations'][p[i]] for i in range(n)):return False
    if len(s['operations'])!=len(q['operations']):return False
    for a,b in zip(s['operations'],q['operations']):
        if a['name']!=b['name'] or a['arity']!=b['arity']:return False
        for args in product(range(n),repeat=a['arity']):
            if p[apply(a,args,n)]!=apply(b,[p[x] for x in args],d):return False
    chain=c['chain']
    if not chain or chain[0]!=partition(s['observations']) or chain[-1]!=p:return False
    if any(signatures(s,x)!=y or x==y for x,y in zip(chain,chain[1:])):return False
    return signatures(s,p)==p

def verify(s,r):
    try:return _verify(s,r)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):return False
