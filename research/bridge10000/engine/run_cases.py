"""Deterministic 1,800 unique semantic inputs; no ID nonce in graph."""
from ordered_bridge import *
from random import Random
from pathlib import Path
from copy import deepcopy
import json,time
R=Path(__file__).parent
def matrix(r,k,n=2):
    if k=='Q':return [[str(F(r.randrange(-8,9),r.randrange(1,5)))for _ in range(n)]for _ in range(n)]
    return [[[str(F(r.randrange(-4,5),r.randrange(1,4))),str(F(r.randrange(-4,5),r.randrange(1,4)))]for _ in range(n)]for _ in range(n)]
def graph(r,k,j):
    n=2 if j%7 else 3;dims={'x':2,'y':2,'z':2+(j%2)}
    scopes=[['x','y'],['z'],['x'],['y','z']]
    if j%3==0:scopes=[['x'],['y'],['z'],['x','z'],[]]
    if j%11==0:scopes=[['y'],['y','z']] # isolated x is summed as identity
    return {'field':k,'dimension':n,'variables':dims,'factors':[{'scope':s,'values':[matrix(r,k,n)for _ in range(prod(dims[v]for v in s))]}for s in scopes],'keep':['y'] if j%4 else ['z','y']}
def commuting(r,j):
    d={'x':2,'y':3};n=2;A=[matrix(r,'Q')for _ in range(2)]
    if j%2==0:
        B=[[[r.randint(1,9),0],[0,r.randint(1,9)]]for _ in range(3)]
        C=[[[r.randint(1,9),0],[0,r.randint(1,9)]]for _ in range(2)]
        cs=['x']
    else:
        # Compatible state pairs commute; incompatible cross-table pairs need not.
        B=[[[1,r.randint(1,9)],[0,1]],[[1,0],[r.randint(1,9),1]],[[2,r.randint(1,9)],[0,2]]]
        C=[]
        for x in range(2):
            for y in range(3):
                a,b=r.randint(0,8),r.randint(1,8)
                C.append([[b*B[y][i][l]+(a if i==l else 0)for l in range(2)]for i in range(2)])
        cs=['x','y']
    return {'field':'Q','dimension':2,'variables':d,'factors':[{'scope':['x'],'values':A},{'scope':['y'],'values':B},{'scope':cs,'values':C}],'keep':['y']}
def noncommuting(r,j):
    a=[r.randint(1,30),r.randint(1,30)]
    B=[[[1,r.randint(1,30)],[0,1]]for _ in range(2)]
    C=[[[1,0],[r.randint(1,30),1]]for _ in range(2)]
    return {'field':'Q','dimension':2,'variables':{'x':2,'y':2},'factors':[{'scope':['x'],'values':[[[z,0],[0,z]]for z in a]},{'scope':['y'],'values':B},{'scope':['x'],'values':C}],'keep':['y']}
def malformed(r,j):
    s=graph(r,'Q(i)'if j%2 else 'Q',j);i=j%6
    if i==0:s['dimension']=0
    elif i==1:s['factors'][0]['scope']=['x','x']
    elif i==2:s['factors'][0]['values'].pop()
    elif i==3:s['factors'][0]['values'][0][0][0]=0.123
    elif i==4:s['keep']=['unknown']
    else:s['variables']['x']=0
    return s
def case_input(family,j,r):
    return graph(r,'Q',j) if family==0 else commuting(r,j)if family==1 else graph(r,'Q(i)',j)if family==2 else noncommuting(r,j)if family in (3,4)else malformed(r,j)
def run(id,family,j,s):
    if family in (0,1,2):
        strategy='commute'if family==1 else 'contiguous'if family==0 else 'auto'
        c=certify(s,strategy=strategy);assert verify(s,c)
        # Exact alternate order, independent of proposal. Complex order falls back safely.
        other=certify(s,list(reversed(c['order'])),'contiguous');assert other['output']==c['output']
        if family==1:assert c['trace'][0]['mode']=='commuting_gather'
        bad=deepcopy(c);bad['oracle_sha256']='0'*64;assert not verify(s,bad)
        opt=optimize(s) if (family==1 or j%3==0)else None
        row={'id':id,'input':{'spec':s,'strategy':strategy},'status':'pass','certificate':c,'reverse_contiguous_exact':True,'tampered_cert_refused':True,'optimization':None}
        if opt:row['optimization']={k:v for k,v in opt.items()if k!='certificate'}
        return row
    if family==3:
        # Literally move B across C; old and reordered are independently enumerated.
        bad=deepcopy(s);bad['factors']=[s['factors'][0],s['factors'][2],s['factors'][1]]
        a=certify(s,strategy='contiguous');wrong=oracle(bad);assert a['output']!=wrong
        return {'id':id,'input':{'spec':s,'wrong_factor_order':[0,2,1]},'status':'counterexample','exact_output':a['output'],'naive_regrouped_output':wrong,'different':True,'certificate':a}
    if family==4:
        try:certify(s,strategy='commute')
        except Refused as e:assert e.witness and e.witness['AB']!=e.witness['BA'];witness=e.witness;reason=str(e)
        else:raise AssertionError('unsafe compact gather admitted')
        a=certify(s,strategy='auto');assert a['trace'][0]['mode']=='contiguous' and a['trace'][0]['fallback_witness']==witness
        return {'id':id,'input':{'spec':s,'strategy':'commute'},'status':'refused','reason':reason,'witness':witness,'fallback_certificate':a}
    reasons=[]
    for fn in (evaluate,oracle,certify,optimize):
        try:fn(s)
        except Refused as e:reasons.append(str(e))
        else:raise AssertionError('invalid graph accepted')
    return {'id':id,'input':{'spec':s,'malformed_kind':['zero_dimension','repeated_axis','missing_table_entry','inexact_float','unknown_output_axis','zero_domain'][j%6]},'status':'refused','reasons':reasons}
def main():
    seen=set();rows=[];start=time.time();r=Random(66078433)
    names=['rational_contiguous','compatible_commuting_gather','complex_ordered','naive_regroup_counterexample','unsafe_commute_refusal','malformed_refusal']
    for family in range(6):
        for j in range(300):
            id=6400+300*family+j
            while True:
                spec=case_input(family,j,r);h=digest(spec)
                if h not in seen:seen.add(h);break
            try:row=run(id,family,j,spec)
            except Exception as e:row={'id':id,'input':{'spec':spec},'status':'failed','error':repr(e)}
            row['family']=names[family];rows.append(row)
            if j%50==49:print(id,names[family],Counter(x['status']for x in rows),round(time.time()-start,2),flush=True)
    assert len(seen)==1800 and [x['id']for x in rows]==list(range(6400,8200))
    (R/'cases.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
    agg={n:dict(Counter(x['status']for x in rows if x['family']==n))for n in names}
    positives=[x for x in rows if x['status']=='pass'];opts=[x['optimization']for x in positives if x['optimization'] is not None]
    summary={'ids':[6400,8199],'cases':len(rows),'unique_actual_graph_inputs':len(seen),'statuses':dict(Counter(x['status']for x in rows)),'families':agg,'positive_certificate_and_reverse_order_verified':len(positives),'optimization_cases':len(opts),'admitted_execution_optimizations':sum(x['admitted']for x in opts),'baseline_execution_matrix_ops':sum(x['baseline_execution_ops']for x in opts),'selected_execution_matrix_ops':sum(x['selected_execution_ops']for x in opts),'selected_commutation_proof_matrix_multiplies':sum(x['selected_proof_matrix_multiplies']for x in opts),'seconds':time.time()-start,'cases_sha256':hashlib.sha256((R/'cases.json').read_bytes()).hexdigest()}
    (R/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary,flush=True)
    assert summary['statuses']=={'pass':900,'counterexample':300,'refused':600},summary
if __name__=='__main__':main()
