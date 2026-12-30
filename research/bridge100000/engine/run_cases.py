"""18,000 unique actual graph inputs; compact case records and selected complete proof traces."""
from local_trace import *
from random import Random
from pathlib import Path
from copy import deepcopy
import json,time
R=Path(__file__).parent

def randscalar(k,r,small=False):
    if k=='boolean':return bool(r.randrange(2))
    if k=='counting':return r.randrange(4)
    if k=='probability':return str(F(r.randrange(1,5),4))
    if k=='rational':return str(F(r.randrange(-4,5),r.randrange(1,3)))
    if k=='amplitude':return [str(F(r.randrange(-2,3),r.randrange(1,3))),str(F(r.randrange(-2,3),r.randrange(1,3)))]
    return 'inf' if r.randrange(9)==0 else str(F(r.randrange(-4,9),r.randrange(1,3)))
def small(k,j,r):
    n=3+j%2;d={chr(97+i):2+(j//3+i)%2 for i in range(n)};v=list(d)
    scopes=[v[:2],v[1:3],v[-1:]]
    if j%5==0:scopes=[v[:1],v[-1:],[]] # one or more isolated hidden variables
    if j%7==0:scopes=[v[:3],v[-2:]]
    # Extra real factors diversify Boolean graphs without metadata nonces.
    scopes.extend([[v[0],v[-1]],[v[-1],v[0]]])
    keep=v[-1:]if j%3 else v[-2:][::-1]
    fs=[{'scope':s,'values':[randscalar(k,r)for _ in range(prod(d[x]for x in s))]}for s in scopes]
    return {'semiring':k,'variables':d,'factors':fs,'keep':keep,'normalize':k=='probability' and j%2==0}
def scalable(k,j,r):
    n=18+j%15;v=[f'v{i:02}'for i in range(n)];d={x:2 for x in v}
    if j%3==0:kind='chain';edges=[(i,i+1)for i in range(n-1)];keep=[v[-1]];order=v[:-1]
    elif j%3==1:kind='tree';edges=[((i-1)//2,i)for i in range(1,n)];keep=[v[0]];order=v[:0:-1]
    else:kind='cycle';edges=[(i,i+1)for i in range(n-1)]+[(n-1,0)];keep=[v[-1]];order=v[:-1]
    fs=[{'scope':[v[a],v[b]],'values':[randscalar(k,r)for _ in range(4)]}for a,b in edges]
    return {'semiring':k,'variables':d,'factors':fs,'keep':keep,'normalize':k=='probability'and j%2==0},order,kind
def star(k,j,r):
    n=8+j%6;v=[f'v{i:02}'for i in range(n+1)];d={x:2 for x in v}
    fs=[{'scope':[v[0],x],'values':[randscalar(k,r)for _ in range(4)]}for x in v[1:]]
    s={'semiring':k,'variables':d,'factors':fs,'keep':[],'normalize':k=='probability'and j%2==0}
    return s,v,v[1:]+v[:1]
def malformed(k,j,r):
    s=small(k,j,r);order=None;i=j%6
    if i==0:s['variables'][next(iter(s['variables']))]=0
    elif i==1:s['factors'][0]['scope']=['a','a']
    elif i==2:s['factors'][0]['values'].pop()
    elif i==3:s['factors'][0]['values'][0]=0.234
    elif i==4:s['keep']=['unknown']
    else:
        if k=='probability':s['normalize']=True;s['factors'][0]['values']=['0']*len(s['factors'][0]['values'])
        else:s['normalize']=True
    return s
def transfer_oracle(s,kind):
    """Independent large-graph recurrence on chain/cycle/tree; no proof trace used."""
    g=parse(s);k=g.kind;fs=g.factors;n=len(g.dims);unit=Ring(k).one
    if kind=='chain':
        m=[unit,unit]
        for f in fs:m=[aggregate(k,[term_product(k,[m[a],f.values[2*a+b]])for a in range(2)])for b in range(2)]
        vals=m
    elif kind=='cycle':
        # Condition on vertex0, sweep the open chain, then close edge.
        groups=[[]for _ in range(2)]
        for x0 in range(2):
            m=[unit if a==x0 else Ring(k).zero for a in range(2)]
            for f in fs[:-1]:m=[aggregate(k,[term_product(k,[m[a],f.values[2*a+b]])for a in range(2)])for b in range(2)]
            for b in range(2):groups[b].append(term_product(k,[m[b],fs[-1].values[2*b+x0]]))
        vals=[aggregate(k,z)for z in groups]
    else:
        # Parent/child edge list in heap order, leaf-to-root message recursion.
        children=[[]for _ in range(n)]
        for i in range(1,n):children[(i-1)//2].append(i)
        m={}
        for i in range(n-1,-1,-1):
            p=[term_product(k,[m[j][a]for j in children[i]])for a in range(2)]
            if i==0:vals=p
            else:
                f=fs[i-1];m[i]=[aggregate(k,[term_product(k,[f.values[2*a+b],p[b]])for b in range(2)])for a in range(2)]
    if g.normalize:
        z=sum(vals,F(0));need(z>0,'zero probability');vals=[x/z for x in vals]
    return foutput(g,vals)

def evidence(c):
    return {'output_sha256':digest(c['output']),'certificate_sha256':digest(c),'steps':len(c['steps']),'peak_local_assignments':c['peak_local_assignments'],'total_local_work':c['total_local_work'],'operations':c['operations']}
def mutate(c,k,j):
    c=deepcopy(c);i=j%7
    if i==0:
        t=c['steps'][0]['table']['values'];t[0]=not t[0]if k=='boolean'else t[0]+1 if k=='counting'else [str(F(t[0][0])+1),t[0][1]]if k=='amplitude'else '0'if t[0]=='inf'else str(F(t[0])+1)
    elif i==1:c['steps'][0]['take']=c['steps'][0]['take']+[999999]
    elif i==2:c['steps'][0]['give']=-1
    elif i==3:c['steps'][0]['eliminate']='unknown'
    elif i==4:c['final_take']=[]
    elif i==5:c['output']['values']=[]
    else:c['steps'][0]['local_assignments']+=1
    return c,['table_value','extra_bucket_id','nonfresh_id','wrong_step_order','missing_final_factor','wrong_output','bad_local_cost'][i]
def run_case(id,k,kind,j,s,extra,examples):
    if kind==0:
        c=certify(s);o=direct_oracle(s);assert c['output']==o
        if j%250==0:examples.append({'id':id,'spec':s,'certificate':c,'direct_output':o})
        return {'id':id,'input':{'spec':s},'status':'pass','family':'small_direct_oracle','global_assignments':prod(s['variables'].values()),'direct_oracle_equal':True,**evidence(c)}
    if kind==1:
        order,structure=extra;c=certify(s,order);size=prod(s['variables'].values());assert size>DIRECT_LIMIT
        try:direct_oracle(s)
        except Refused:pass
        else:raise AssertionError
        assert c['output']==transfer_oracle(s,structure) and c['peak_local_assignments']<=8
        if j%100==0:examples.append({'id':id,'spec':s,'certificate':c,'transfer_output':c['output'],'structure':structure})
        return {'id':id,'input':{'spec':s,'order':order},'status':'pass','family':'large_'+structure,'global_assignments':size,'direct_oracle_refused':True,'specialized_transfer_oracle_equal':True,**evidence(c)}
    if kind==2:
        c=certify(s);bad,reason=mutate(c,k,j);assert not verify_certificate(s,bad)
        if j%250==0:examples.append({'id':id,'spec':s,'certificate':c,'tampered_certificate':bad,'mutation':reason})
        return {'id':id,'input':{'spec':s,'mutation':reason},'status':'counterexample','family':'tampered_trace','correct_certificate_sha256':digest(c),'tampered_certificate_sha256':digest(bad),'tampered_refused':True}
    if kind==3:
        try:certify(s)
        except Refused as e:reason=str(e)
        else:raise AssertionError('malformed accepted')
        return {'id':id,'input':{'spec':s},'status':'refused','family':'malformed','reason':reason}
    bad,good=extra
    try:certify(s,bad,64)
    except Refused as e:reason=str(e);assert reason=='induced local assignment cap exceeded'
    else:raise AssertionError('bad order accepted')
    c=certify(s,good,64);assert c['peak_local_assignments']<=4
    if j%250==0:examples.append({'id':id,'spec':s,'certificate':c,'rejected_order':bad})
    return {'id':id,'input':{'spec':s,'rejected_order':bad,'admitted_order':good,'local_cap':64},'status':'refused','family':'width_cap_bad_order','reason':reason,'same_graph_good_order_verified':True,**evidence(c)}
def main():
    rows=[];examples=[];seen=set();start=time.time();r=Random(170923383)
    for di,k in enumerate(DOMAINS):
        for kind,num in enumerate([1000,500,500,500,500]):
            offset=sum([1000,500,500,500,500][:kind])
            for j in range(num):
                id=64000+di*3000+offset+j
                while True:
                    extra=None
                    if kind==1:s,order,structure=scalable(k,j,r);extra=(order,structure)
                    elif kind==4:s,bad,good=star(k,j,r);extra=(bad,good)
                    elif kind==3:s=malformed(k,j,r)
                    else:s=small(k,j,r)
                    h=digest(s)
                    if h not in seen:seen.add(h);break
                try:row=run_case(id,k,kind,j,s,extra,examples)
                except Exception as e:row={'id':id,'input':{'spec':s},'status':'failed','family':str(kind),'error':repr(e)}
                row['domain']=k;rows.append(row)
                if j%250==249:print(id,k,kind,Counter(x['status']for x in rows),round(time.time()-start,1),flush=True)
    assert len(seen)==18000 and [r['id']for r in rows]==list(range(64000,82000))
    (R/'cases.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
    (R/'example-certificates.json').write_text(json.dumps(examples,separators=(',',':'))+'\n')
    agg={k:dict(Counter(r['status']for r in rows if r['domain']==k))for k in DOMAINS};large=[r for r in rows if r['family'].startswith('large_')]
    summary={'ids':[64000,81999],'cases':len(rows),'unique_actual_graph_inputs':len(seen),'statuses':dict(Counter(r['status']for r in rows)),'domain_statuses':agg,'small_global_oracle_positives':sum(r['family']=='small_direct_oracle'for r in rows),'large_transfer_oracle_positives':len(large),'large_max_global_assignments':max(r.get('global_assignments',0)for r in large),'large_max_local_assignments':max(r.get('peak_local_assignments',0)for r in large),'tampered_proof_refusals':sum(r['family']=='tampered_trace'for r in rows),'same_graph_bad_order_refused_good_order_admitted':sum(r['family']=='width_cap_bad_order'for r in rows),'complete_example_certificates':len(examples),'seconds':time.time()-start,'cases_sha256':hashlib.sha256((R/'cases.json').read_bytes()).hexdigest()}
    (R/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary,flush=True)
    assert summary['statuses']=={'pass':9000,'counterexample':3000,'refused':6000}
if __name__=='__main__':main()
