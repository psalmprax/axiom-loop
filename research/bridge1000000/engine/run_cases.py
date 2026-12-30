"""One million campaign track: 180k genuine graph+edit inputs, six independent workers."""
from incremental_trace import *
from random import Random
from pathlib import Path
from copy import deepcopy
from collections import Counter
import gzip,time,hashlib,sys,multiprocessing as mp,os
R=Path(__file__).parent

def randscalar(k,r):
    if k=='boolean':return bool(r.randrange(2))
    if k=='counting':return r.randrange(5)
    if k=='probability':return str(F(r.randrange(1,5),4))
    if k=='rational':return str(F(r.randrange(-4,5),r.randrange(1,3)))
    if k=='amplitude':return [str(F(r.randrange(-2,3),r.randrange(1,3))),str(F(r.randrange(-2,3),r.randrange(1,3)))]
    return 'inf' if r.randrange(9)==0 else str(F(r.randrange(-4,9),r.randrange(1,3)))
def small(k,j,r):
    n=3+j%3;v=[f'x{i}'for i in range(n)];d={x:2+(j//3+i)%2 for i,x in enumerate(v)}
    # Independent leaves into retained center, plus actual center factor or local cycles.
    roots=v[:1];scopes=[[v[0],x]for x in v[1:]]
    scopes+= [v[:1],v[-2:]]
    if j%5==0:scopes+=[[v[0],v[1]],v[-1:]]
    fs=[{'scope':s,'values':[randscalar(k,r)for _ in range(L.prod(d[x]for x in s))]}for s in scopes]
    keep=roots if j%4 else [v[0],v[-1]]
    order=[x for x in v[1:]if x not in keep]
    return {'semiring':k,'variables':d,'factors':fs,'keep':keep,'normalize':k=='probability'and j%2==0},order,'small'
def large(k,j,r):
    n=14+j%5;v=[f'v{i:02}'for i in range(n)];d={x:2 for x in v}
    if j%2==0:
        kind='chain';edges=[(i,i+1)for i in range(n-1)];keep=[v[-1]];order=v[:-1]
    else:
        kind='tree';edges=[((i-1)//2,i)for i in range(1,n)];keep=[v[0]];order=v[:0:-1]
    fs=[{'scope':[v[a],v[b]],'values':[randscalar(k,r)for _ in range(4)]}for a,b in edges]
    return {'semiring':k,'variables':d,'factors':fs,'keep':keep,'normalize':k=='probability'and j%3==0},order,kind
def edit_for(s,k,r,large_kind=False):
    fs=s['factors'];i=r.randrange(len(fs)//2,len(fs))if large_kind else r.randrange(len(fs));old=fs[i];vals=list(old['values']);j=r.randrange(len(vals))
    a=vals[j]
    while True:
        b=randscalar(k,r)
        if b!=a:vals[j]=b;break
    return {'factor':i,'expected_old_sha256':digest(old),'values':vals}
def transfer(s,kind):
    g=L.parse(s);k=g.kind;fs=g.factors;n=len(g.dims);unit=L.Ring(k).one
    if kind=='chain':
        m=[unit,unit]
        for f in fs:m=[L.aggregate(k,[L.term_product(k,[m[a],f.values[2*a+b]])for a in range(2)])for b in range(2)]
        vals=m
    else:
        children=[[]for _ in range(n)]
        for i in range(1,n):children[(i-1)//2].append(i)
        m={}
        for i in range(n-1,-1,-1):
            p=[L.term_product(k,[m[j][a]for j in children[i]])for a in range(2)]
            if i==0:vals=p
            else:
                f=fs[i-1];m[i]=[L.aggregate(k,[L.term_product(k,[f.values[2*a+b],p[b]])for b in range(2)])for a in range(2)]
    if g.normalize:
        z=sum(vals,F(0));need(z>0,'zero probability');vals=[x/z for x in vals]
    return L.foutput(g,vals)
def malformed_edit(s,e,j):
    q=deepcopy(e);i=j%6
    if i==0:q.pop('values')
    elif i==1:q['factor']=-1
    elif i==2:q['values'].pop()
    elif i==3:q['values'][0]=0.1
    elif i==4:q['values']=list(s['factors'][e['factor']]['values'])
    else:q['scope']=['not-allowed']
    return q
def stale_edit(s,e,j):
    q=deepcopy(e);i=e['factor'];q['expected_old_sha256']=digest(s['factors'][(i+1)%len(s['factors'])])
    # scope differences ensure distinct factor identity; deterministic explicit wrong digest if duplicate.
    if q['expected_old_sha256']==e['expected_old_sha256']:q['expected_old_sha256']='0'*64
    return q
def result_positive(s,order,kind,e,cache,j,examples,id):
    # prepare() checked the entire baseline; fast internal route only uses this local freshly verified immutable-in-use cache.
    d=_checked(cache,e,False);oracle=_checked(cache,e,True);assert oracle==d
    new,g=patch_spec(s,e);f=L.build_certificate(new,order);assert d['certificate']==f
    if kind=='small':assert f['output']==L.direct_oracle(new)
    else:
        assert L.prod(new['variables'].values())>L.DIRECT_LIMIT
        assert f['output']==transfer(new,kind)
    # Exercise public checked path and full updated local verifier on a deterministic subset.
    if j%200==0:
        assert apply_update(cache,e)==d and verify_transition(cache,e,d)
        assert L.verify_certificate(new,f)
    if j%3000==0:
        nextcache=commit_update(cache,e,d);assert validate_cache(nextcache)
        try:apply_update(nextcache,e)
        except Refused:pass
        else:raise AssertionError('stale previous edit admitted after commit')
        examples.append({'id':id,'cache':cache,'edit':e,'transition':d,'fresh_certificate':f})
    return {'id':id,'input':{'spec':s,'order':order,'edit':e},'status':'pass','family':'positive_'+kind,'metrics':d['metrics'],'fresh_certificate_sha256':digest(f),'output_sha256':digest(f['output']),'independent_transition_equal':True,'independent_oracle_equal':True}
# Imported star excludes underscore; explicit private fast path for freshly verified baseline only.
from incremental_trace import _update_checked as _checked

def hostile(s,order,e,cache,j,id,examples):
    mode=j%6;label=['forged_receipt','stale_base_input','omitted_dag_edge','wrong_invalidation','stale_node_table','forged_output'][mode]
    if mode<3:
        bad=deepcopy(cache)
        if mode==0:bad['receipts'][0]['output_sha256']='0'*64
        elif mode==1:bad['spec']['factors'][e['factor']]['values']=e['values']
        else:
            n=next(n for n in bad['nodes']if n['deps']);n['deps']=n['deps'][1:]
        assert not validate_cache(bad)
        try:apply_update(bad,e)
        except Refused:pass
        else:raise AssertionError('corrupt cache admitted')
        badhash=digest(bad)
        if j%3000==0:examples.append({'id':id,'cache':cache,'edit':e,'bad_cache':bad})
    else:
        d=_checked(cache,e);bad=deepcopy(d)
        if mode==3:bad['invalidated_nodes']=bad['invalidated_nodes'][1:]
        elif mode==4:
            # Even if a numerical table happens unchanged, stale receipt hash must not be trusted.
            nid=d['invalidated_nodes'][0];i=next(i for i,n in enumerate(cache['nodes'])if n['id']==nid)
            bad['receipts'][i]['inputs']=cache['receipts'][i]['inputs']
            if bad['receipts'][i]==d['receipts'][i]:bad['receipts'][i]['output_sha256']='0'*64
        else:bad['certificate']['output']['values']=[]
        assert not verify_transition(cache,e,bad);badhash=digest(bad)
        if j%3000==0:examples.append({'id':id,'cache':cache,'edit':e,'bad_transition':bad})
    return {'id':id,'input':{'spec':s,'order':order,'edit':e,'attack':label},'status':'counterexample','family':'hostile_cache','attack_refused':True,'tampered_sha256':badhash}
def refuse(s,order,e,cache,id,family):
    try:apply_update(cache,e)
    except Refused as x:reason=str(x)
    else:raise AssertionError('bad edit accepted')
    return {'id':id,'input':{'spec':s,'order':order,'edit':e},'status':'refused','family':family,'reason':reason}

def worker(di):
    k=L.DOMAINS[di];r=Random(170382920+di*60029);seen=set();counts=Counter();families=Counter();metrics=Counter();examples=[];start=time.time();path=R/f'domain-{di}.jsonl.gz'
    nrows=0
    with gzip.open(path,'wt',compresslevel=3,encoding='utf-8')as out,open(R/f'domain-{di}.log','w')as log:
        for kind,num in enumerate([12000,3000,6000,4500,4500]):
            off=sum([12000,3000,6000,4500,4500][:kind])
            for j in range(num):
                id=640000+di*30000+off+j
                while True:
                    s,order,form=large(k,j,r)if kind==1 else small(k,j,r);e=edit_for(s,k,r,kind==1)
                    if kind==3:e=malformed_edit(s,e,j)
                    elif kind==4:e=stale_edit(s,e,j)
                    # uniqueness is on actual graph+edit, including nonmalicious original data; no ID nonce.
                    h=digest({'spec':s,'edit':e})
                    if h not in seen:seen.add(h);break
                try:
                    cache=prepare(s,order)
                    if kind in (0,1):row=result_positive(s,order,form,e,cache,j,examples,id)
                    elif kind==2:row=hostile(s,order,e,cache,j,id,examples)
                    else:row=refuse(s,order,e,cache,id,'malformed_edit'if kind==3 else 'stale_input_edit')
                except Exception as x:row={'id':id,'input':{'spec':s,'order':order,'edit':e},'status':'failed','family':str(kind),'error':repr(x)}
                row['domain']=k;out.write(json.dumps(row,separators=(',',':'))+'\n');nrows+=1;counts[row['status']]+=1;families[row['family']]+=1
                if row['status']=='pass':metrics.update(row['metrics'])
                if j%1000==999:print(id,k,kind,dict(counts),round(time.time()-start,1),file=log,flush=True)
    s={'domain':k,'ids':[640000+di*30000,669999+di*30000],'cases':nrows,'unique_graph_edit_inputs':len(seen),'statuses':dict(counts),'families':dict(families),'positive_metrics':dict(metrics),'seconds':time.time()-start,'examples':len(examples)}
    (R/f'domain-{di}-summary.json').write_text(json.dumps(s,indent=2)+'\n');(R/f'domain-{di}-examples.json').write_text(json.dumps(examples,separators=(',',':'))+'\n')
    assert nrows==30000 and len(seen)==30000 and counts=={'pass':15000,'counterexample':6000,'refused':9000},s
    return s
def main():
    if len(sys.argv)>1:
        print(worker(int(sys.argv[1])));return
    start=time.time()
    with mp.Pool(6)as pool:results=pool.map(worker,range(6))
    # Concatenated gzip members are standard gzip; exact ascending IDs on decompression.
    with open(R/'cases.jsonl.gz','wb')as o:
        for i in range(6):
            with open(R/f'domain-{i}.jsonl.gz','rb')as f:
                while True:
                    b=f.read(4<<20)
                    if not b:break
                    o.write(b)
    ex=[];counts=Counter();metrics=Counter();families=Counter()
    for i,s in enumerate(results):
        counts.update(s['statuses']);families.update(s['families']);metrics.update(s['positive_metrics']);ex.extend(json.loads((R/f'domain-{i}-examples.json').read_text()))
    (R/'example-transitions.json').write_text(json.dumps(ex,separators=(',',':'))+'\n')
    summary={'ids':[640000,819999],'cases':sum(s['cases']for s in results),'unique_graph_edit_inputs':sum(s['unique_graph_edit_inputs']for s in results),'statuses':dict(counts),'families':dict(families),'positive_metrics':dict(metrics),'domains':results,'example_transitions':len(ex),'seconds':time.time()-start,'cases_sha256':hashlib.sha256((R/'cases.jsonl.gz').read_bytes()).hexdigest()}
    (R/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary,flush=True)
if __name__=='__main__':main()
