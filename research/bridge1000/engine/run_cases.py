"""Deterministic 180 assigned cases; pass/refusal/counterexample statuses are explicit."""
from representation_bridge import *
from copy import deepcopy
from random import Random
from pathlib import Path
import json,time
R=Path(__file__).parent

def randscalar(k,r):
    if k=='boolean':return bool(r.randrange(2))
    if k=='counting':return r.randrange(5)
    if k=='probability':return str(Fraction(r.randrange(1,5),4))
    if k=='rational':return str(Fraction(r.randrange(-7,8),r.randrange(1,5)))
    if k=='amplitude':return [str(Fraction(r.randrange(-5,6),r.randrange(1,4))),str(Fraction(r.randrange(-5,6),r.randrange(1,4)))]
    return 'inf' if r.randrange(7)==0 else str(Fraction(r.randrange(-5,10),r.randrange(1,4)))
def graph(k,i):
    r=Random(640000+i);n=1+i%5;d={chr(97+j):2+r.randrange(2)for j in range(n)}
    axes=list(d);keep=r.sample(axes,r.randrange(n+1));fs=[]
    for j in range(i%7):
        scope=r.sample(axes,r.randrange(0,min(n,3)+1))
        fs.append({'scope':scope,'values':[randscalar(k,r)for _ in range(prod(d[v]for v in scope))]})
    # Deterministic chain/star on every fifth input, deliberately bad default order.
    if i%5==4:
        d={'c':3,'a':2,'b':3,'d':2,'e':2};axes=list(d);keep=['e'];fs=[{'scope':['c',x],'values':[randscalar(k,r)for _ in range(3*d[x])]}for x in ('a','b','d','e')]
    s={'semiring':k,'variables':d,'factors':fs,'keep':keep,'normalize':k=='probability'and i%2==0}
    return s,r

def positive(k,j,id):
    spec,r=graph(k,j)
    # Include two distinct cases with keep-order changed and factor order permuted.
    c=certify(spec)
    assert verify(spec,c) and c['output']==oracle(spec)
    rev=list(reversed(c['order']));q=certify(spec,rev);assert q['output']==c['output'] and verify(spec,q)
    tamper=deepcopy(c);tamper['independent_oracle_sha256']='0'*64;assert not verify(spec,tamper)
    rename={v:'chart_'+v for v in spec['variables']}
    perms={v:r.sample(range(n),n)for v,n in spec['variables'].items()}
    ax={i:r.sample(f['scope'],len(f['scope']))for i,f in enumerate(spec['factors'])}
    chart=transport_certificate(spec,rename,perms,ax)
    assert chart['exact'] and chart['source']['output']==c['output']
    opt=optimize(spec);assert opt['certificate']['output']==c['output'] and verify(spec,opt['certificate'])
    if k=='amplitude':
        # False normalization allowed zero norm. Born rule is not used as factor arithmetic.
        weights=born_probability(c['output'],False)
        assert all(Fraction(x)>=0 for x in weights['values'])
    else:weights=None
    return {'id':id,'domain':k,'input':{'spec':spec,'rename':rename,'state_permutations':perms,'factor_axis_orders':{str(i):a for i,a in ax.items()}},'status':'pass','certificate':c,'reverse_order_exact':True,'tampered_certificate_refused':True,'transported_output':chart['target']['output'],'transported_spec_sha256':digest(chart['transported_spec']),'pullback_values':chart['pullback_values'],'optimization':{'baseline_operations':opt['baseline_operations'],'proposal_operations':opt['proposal_operations'],'admitted':opt['admitted'],'saved_operations':opt['saved_operations'],'selected_order':opt['certificate']['order']},'born_weights_if_amplitude':weights}

def malformed(k,j,id):
    badval={'boolean':1,'counting':-1,'probability':'3/2','rational':0.1,'amplitude':['1',0,2],'minplus':'nan'}[k]
    r=Random(78000+j)
    s={'semiring':k,'variables':{'x':2},'factors':[{'scope':['x'],'values':[randscalar(k,r),randscalar(k,r)]}],'keep':[],'normalize':False}
    if j==0:s['variables']['x']=0
    elif j==1:s['factors'][0]['scope']=['x','x']
    elif j==2:s['factors'][0]['values'].pop()
    elif j==3:s['factors'][0]['values'][0]=badval
    else:
        s['normalize']=True
        if k=='probability':s['factors'][0]['values']=['0','0']
    messages=[]
    for fn in (evaluate,oracle,certify,optimize):
        try:fn(s)
        except Refused as e:messages.append(str(e))
        else:raise AssertionError(fn.__name__+' accepted malformed input')
    return {'id':id,'domain':k,'input':{'spec':s,'malformed_kind':['zero_dimension','repeated_axis','shape_mismatch','invalid_scalar','illegal_or_zero_normalization'][j]},'status':'refused','refusals':messages}

def counterexample(k,j,id):
    n=j+2;scope=['x'];d={'x':n};keep=[];norm=False
    if k=='boolean':
        fs=[{'scope':scope,'values':[True]*n}];wrong=n;explanation='Boolean existence is OR, not number of satisfying assignments.'
    elif k=='counting':
        fs=[{'scope':scope,'values':[j+2]*n}];wrong=1;explanation='Counting cannot collapse positive multiplicities to Boolean truth.'
    elif k=='probability':
        d={'x':2};keep=['x'];norm=True
        fs=[{'scope':scope,'values':[f'1/{n+1}',f'1/{n+2}']}];wrong=fs[0]['values'];explanation='Raw nonzero weights are not normalized probabilities.'
    elif k=='rational':
        d={'x':2};fs=[{'scope':scope,'values':[j+1,-j-1]}];wrong=str(2*(j+1));explanation='Signed rational cancellation vanishes, unlike sum of magnitudes.'
    elif k=='amplitude':
        d={'x':2};a=[j+1,j%2];fs=[{'scope':scope,'values':[a,[-x for x in a]]}];wrong=str(2*(a[0]**2+a[1]**2));explanation='Born squared-magnitude after coherent sum is 0, not sum of per-term magnitudes squared.'
    else:
        d={'x':3};a=['0',str(n),'inf'];b=[str(n),'0','inf'];fs=[{'scope':scope,'values':a},{'scope':scope,'values':b}];wrong='0';explanation='Independent minima may occur at different assignments; min-plus requires shared state.'
    s={'semiring':k,'variables':d,'factors':fs,'keep':keep,'normalize':norm};c=certify(s);assert verify(s,c)
    actual=c['output']['values']
    comparison=born_probability(c['output'],False)['values'][0]if k=='amplitude'else actual if k=='probability'else actual[0]
    assert comparison!=wrong and not (k=='boolean'and wrong==1)
    # Explicit invalid chart must be refused; this is a separate negative control.
    try:transport(s,state_permutations={'x':[0]*d['x']})
    except Refused as e:transport_refused=str(e)
    else:raise AssertionError('nonbijective chart admitted')
    # Corrupted output receipt fails even when value syntax is valid.
    t=deepcopy(c);t['output']['values']=[]
    assert not verify(s,t)
    return {'id':id,'domain':k,'input':{'spec':s,'deliberately_wrong_result':wrong},'status':'counterexample','explanation':explanation,'exact_output':c['output'],'actual_comparison':comparison,'wrong_result_rejected':True,'nonbijective_chart_refused':transport_refused,'tampered_output_receipt_refused':True,'certificate':c}

def main():
    rows=[];t=time.time()
    for a,k in enumerate(DOMAINS):
        for j in range(30):
            id=640+30*a+j
            try:
                r=positive(k,j,id)if j<20 else malformed(k,j-20,id)if j<25 else counterexample(k,j-25,id)
            except Exception as e:
                r={'id':id,'domain':k,'input':{'case':j},'status':'failed','error':repr(e)}
            rows.append(r);print(id,k,r['status'],r.get('error',''),flush=True)
    assert [r['id']for r in rows]==list(range(640,820))
    (R/'cases.json').write_text(json.dumps(rows,indent=2)+'\n')
    aggregate={k:{s:sum(r['domain']==k and r['status']==s for r in rows)for s in ('pass','refused','counterexample','failed')}for k in DOMAINS}
    positive_rows=[r for r in rows if r['status']=='pass']
    stats={'case_count':len(rows),'ids':[640,819],'domains':aggregate,'positive_cases':len(positive_rows),'accepted_optimizations':sum(r['optimization']['admitted']for r in positive_rows),'certified_saved_semiring_ops':sum(r['optimization']['saved_operations']for r in positive_rows),'seconds':time.time()-t,'case_digest':digest(rows)}
    (R/'summary.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
    assert all(v=={'pass':20,'refused':5,'counterexample':5,'failed':0}for v in aggregate.values())
if __name__=='__main__':main()
