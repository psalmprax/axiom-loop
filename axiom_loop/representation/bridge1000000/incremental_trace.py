"""Fixed-schedule exact incremental six-semiring local proof replay.
Baseline local proof validated before cache reuse; no global assignment enumeration."""
from dataclasses import dataclass
from fractions import Fraction as F
from collections import Counter
import json
from . import base_local_trace as L
from .base_local_trace import Refused,digest,need

def nodes_from_verified(g,c):
    out=[]
    for step in c['steps']:
        out.append({'id':step['give'],'deps':list(step['take']),'eliminate':step['eliminate'],'scope':list(step['table']['scope']),'local_assignments':step['local_assignments']})
    out.append({'id':len(g.factors)+len(c['steps']),'deps':list(c['final_take']),'eliminate':None,'scope':list(g.keep),'local_assignments':c['final_local_assignments']})
    return out

def factor_tables(g):return {i:L.table(g.kind,f)for i,f in enumerate(g.factors)}
def verified_tables(g,c):
    t=factor_tables(g)
    for step in c['steps']:t[step['give']]=step['table']
    t[len(g.factors)+len(c['steps'])]=c['raw_final_table'];return t
def receipt(plan_hash,node,hashes,out_table):
    return {'plan_sha256':plan_hash,'node_sha256':digest(node),'inputs':[[i,hashes[i]]for i in node['deps']],'output_sha256':digest(out_table)}
def receipts_from_verified(g,c,nodes):
    t=verified_tables(g,c);h={i:digest(x)for i,x in t.items()};ph=digest(nodes)
    return [receipt(ph,n,h,t[n['id']])for n in nodes]
def cache_binding(spec,c,nodes,rs):return digest({'input_sha256':digest(spec),'certificate_sha256':digest(c),'plan_sha256':digest(nodes),'receipts_sha256':digest(rs)})
def prepare(spec,order=None,local_cap=L.HARD_LOCAL):
    c=L.certify(spec,order,local_cap);g=L.parse(spec);nodes=nodes_from_verified(g,c);rs=receipts_from_verified(g,c,nodes)
    return {'schema':'finite-incremental-semiring/v1','spec':spec,'certificate':c,'nodes':nodes,'receipts':rs,'cache_sha256':cache_binding(spec,c,nodes,rs)}
def validate_cache(cache,local_cap=L.HARD_LOCAL):
    try:
        need(type(cache)is dict and set(cache)=={'schema','spec','certificate','nodes','receipts','cache_sha256'} and cache['schema']=='finite-incremental-semiring/v1','invalid baseline cache schema')
        spec,c=cache['spec'],cache['certificate'];need(L.verify_certificate(spec,c,local_cap),'baseline proof failed')
        g=L.parse(spec);nodes=nodes_from_verified(g,c);need(cache['nodes']==nodes and digest(cache['nodes'])==digest(nodes),'dependency DAG differs')
        rs=receipts_from_verified(g,c,nodes);need(cache['receipts']==rs and digest(cache['receipts'])==digest(rs),'forged dependency receipt')
        need(cache['cache_sha256']==cache_binding(spec,c,nodes,rs),'stale cache binding')
        return True
    except (Refused,TypeError,KeyError,ValueError,OverflowError):return False
def patch_spec(spec,edit):
    need(type(edit)is dict and {'factor','expected_old_sha256','values'}<=set(edit)<={'factor','expected_old_sha256','values','expected_cache_sha256'},'invalid edit schema; only fixed-scope value replacement supported')
    i=edit['factor'];fs=spec['factors'];need(type(i)is int and 0<=i<len(fs),'invalid input factor id')
    need(edit['expected_old_sha256']==digest(fs[i]),'stale input factor content binding')
    need(type(edit['values'])is list,'replacement table required')
    h={**spec,'factors':list(fs)};h['factors'][i]={'scope':list(fs[i]['scope']),'values':edit['values']}
    g0=L.parse(spec);g1=L.parse(h)
    need(L.table(g0.kind,g0.factors[i])!=L.table(g1.kind,g1.factors[i]),'no semantic input change')
    return h,g1
def produce_local(g,fs,axes,v):
    """Independent producer loops with explicit variable environment, not checker strides."""
    R=L.Ring(g.kind);out=[]
    for a in L.assignment(axes,g.dims):
        e=dict(zip(axes,a));s=R.zero
        for z in range(g.dims[v])if v is not None else (None,):
            if v is not None:e[v]=z
            p=R.one
            for f in fs:p=L.scalar_bound(g.kind,R.mul(p,f.values[L.offset(f.scope,e,g.dims)]))
            s=L.scalar_bound(g.kind,R.add(s,p))
        out.append(s)
    return tuple(out)
def decode_table(k,t):
    return L.Factor(tuple(t['scope']),tuple(L.scalar(k,x)for x in t['values']))

def _update_checked(cache,edit,checker=False):
    spec=cache['spec'];c=cache['certificate'];nodes=cache['nodes'];rs=cache['receipts']
    if type(edit)is dict and 'expected_cache_sha256' in edit:need(edit['expected_cache_sha256']==cache['cache_sha256'],'stale whole-cache version binding')
    new,g=patch_spec(spec,edit)
    # DAG closure includes changed leaf and *all* descendants even if numerical output unchanged.
    affected={edit['factor']};rebuild=[];reused=[]
    for n in nodes:
        if affected.intersection(n['deps']):affected.add(n['id']);rebuild.append(n['id'])
        else:reused.append(n['id'])
    changed=set(rebuild);oldg=L.parse(spec);oldt=verified_tables(oldg,c)
    tables=factor_tables(g);hashes={i:digest(t)for i,t in tables.items()};newrs=[];ph=digest(nodes);steps=[];work=0;fresh_work=0
    contract=L.independent_contract if checker else produce_local
    for j,n in enumerate(nodes):
        idx=n['id'];deps=n['deps'];v=n['eliminate'];axes=n['scope'];size=n['local_assignments'];w=size*(len(deps)+1);fresh_work+=w
        if idx in changed:
            fs=[decode_table(g.kind,tables[i])for i in deps]
            vals=contract(g,fs,axes,v);t=L.table(g.kind,L.Factor(tuple(axes),vals));work+=w
            r=receipt(ph,n,hashes,t)
        else:
            t=oldt[idx];r=receipt(ph,n,hashes,t)
            # All dependency hashes and output digest must remain exactly bound to the old proof.
            need(r==rs[j],'unaffected cached receipt content mismatch')
        tables[idx]=t;hashes[idx]=digest(t);newrs.append(r)
        if v is not None:steps.append({'eliminate':v,'take':deps,'give':idx,'table':t,'local_assignments':size})
    last=nodes[-1];raw=tables[last['id']];vals=list(decode_table(g.kind,raw).values)
    if g.normalize:
        z=sum(vals,F(0));need(z>0,'probability zero partition');vals=[x/z for x in vals]
    result={**c,'spec_sha256':digest(new),'steps':steps,'final_take':last['deps'],'raw_final_table':raw,'final_local_assignments':last['local_assignments'],'output':L.foutput(g,vals)}
    return {'schema':'finite-incremental-update/v1','base_cache_sha256':cache['cache_sha256'],'edit_sha256':digest(edit),'edited_spec_sha256':digest(new),'invalidated_nodes':rebuild,'reused_nodes':reused,'receipts':newrs,'certificate':result,'metrics':{'rebuilt_nodes':len(rebuild),'reused_nodes':len(reused),'fresh_nodes':len(nodes),'rebuilt_local_work':work,'fresh_local_work':fresh_work,'saved_local_work':fresh_work-work}}
def apply_update(cache,edit,local_cap=L.HARD_LOCAL):
    need(validate_cache(cache,local_cap),'invalid/stale baseline cache');return _update_checked(cache,edit)
def verify_transition(cache,edit,delta,local_cap=L.HARD_LOCAL):
    try:
        need(validate_cache(cache,local_cap),'invalid/stale baseline cache')
        expected=_update_checked(cache,edit,True)
        return type(delta)is dict and delta==expected and digest(delta)==digest(expected)
    except (Refused,TypeError,KeyError,ValueError,OverflowError):return False
def commit_update(cache,edit,delta,local_cap=L.HARD_LOCAL):
    """Issue next complete cache only after transition verification; supports repeated edits."""
    need(verify_transition(cache,edit,delta,local_cap),'invalid incremental transition')
    spec,g=patch_spec(cache['spec'],edit);c=delta['certificate'];nodes=cache['nodes'];rs=delta['receipts']
    return {'schema':'finite-incremental-semiring/v1','spec':spec,'certificate':c,'nodes':nodes,'receipts':rs,'cache_sha256':cache_binding(spec,c,nodes,rs)}
