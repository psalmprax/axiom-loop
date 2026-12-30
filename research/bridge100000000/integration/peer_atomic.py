"""Independent exact finite-assignment referee of atomic batch editing."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import copy,random,json
from collections import Counter
import atomic_batch as B
P=Path(__file__).parent
def trans(k,x):
    if k=='amplitude':return (F(x[0]),F(x[1]))
    if k in ('boolean','counting'):return x
    if k=='minplus'and x=='inf':return None
    return F(x)
def prod2(k,a,b):
    if k=='amplitude':return (a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0])
    if k=='boolean':return a and b
    if k=='minplus':return None if a is None or b is None else a+b
    return a*b
def sum2(k,a,b):
    if k=='amplitude':return (a[0]+b[0],a[1]+b[1])
    if k=='boolean':return a or b
    if k=='minplus':return b if a is None else a if b is None else min(a,b)
    return a+b
def emit(k,a):
    if k=='amplitude':return [str(x) for x in a]
    if k in ('boolean','counting'):return a
    return 'inf'if a is None else str(a)
def literal(s):
    k=s['semiring'];dims=s['variables'];keys=list(dims);keep=s['keep']
    z= False if k=='boolean' else (0,0)if k=='amplitude' else None if k=='minplus'else 0
    one=True if k=='boolean'else (1,0)if k=='amplitude'else 0 if k=='minplus'else 1
    out={a:z for a in product(*(range(dims[v])for v in keep))}
    for a in product(*(range(dims[x])for x in keys)):
        env=dict(zip(keys,a));term=one
        for f in s['factors']:
            idx=0
            for v in f['scope']:idx=idx*dims[v]+env[v]
            term=prod2(k,term,trans(k,f['values'][idx]))
        y=tuple(env[v]for v in keep);out[y]=sum2(k,out[y],term)
    vals=list(out.values())
    if s.get('normalize'):
        zz=sum(vals)
        if zz<=0:return None
        vals=[x/zz for x in vals]
    return [emit(k,x)for x in vals]
def E(cache,i,vals):return {'factor':i,'expected_old_sha256':B.digest(cache['spec']['factors'][i]),'values':vals}
def refusal(fn):
    try:fn();return False
    except B.Refused:return True
def main():
    c=Counter();r=random.Random(301230);tamper={}
    for k in ('boolean','counting','probability','rational','amplitude','minplus'):
      def val():
        if k=='boolean':return bool(r.randrange(2))
        if k=='counting':return r.randrange(5)
        if k=='probability':return str(F(r.randrange(1,6),6))
        if k=='rational':return str(F(r.randrange(-6,7),7))
        if k=='amplitude':return [str(F(r.randrange(-6,7),7)),str(F(r.randrange(-6,7),7))]
        return 'inf'if r.randrange(5)==0 else str(F(r.randrange(-6,7),7))
      for j in range(12):
        s=dict(semiring=k,variables={'x':2,'y':2,'z':2,'w':2},factors=[dict(scope=sc,values=[val()for _ in range(2**len(sc))])for sc in [['x','y'],['y'],['z','w'],['w']]],keep=['w'])
        if k=='probability':s['normalize']=True
        cache=B.I.prepare(s,order=['x','y','z']);base=copy.deepcopy(cache)
        es=[]
        for i in ([0,1] if j%2==0 else [0,2,3]):
            v=list(s['factors'][i]['values']);y=v[0]
            while v[0]==y:v[0]=val()
            es.append(E(cache,i,v))
        batch=dict(expected_cache_sha256=cache['cache_sha256'],edits=es);d=B.apply_batch(cache,batch)
        assert B.verify_batch(cache,batch,d);committed=B.commit_batch(cache,batch,d);assert B.I.validate_cache(committed)
        assert cache==base and d['certificate']['output']['values']==literal(committed['spec'])
        c['valid']+=1;c['reused_nodes']+=d['metrics']['reused_nodes']
        rev={**batch,'edits':es[::-1]};rr=B.apply_batch(cache,rev)
        assert rr['certificate']==d['certificate'] and rr['batch_sha256']!=d['batch_sha256']
        assert not B.verify_batch(cache,rev,d)
        c['reversed_batch_binding']+=1
        assert refusal(lambda:B.apply_batch(committed,batch));c['stale_cache']+=1
        for name,edit in [('duplicate',{**batch,'edits':[es[0],es[0]]}),('incorrect_old',{**batch,'edits':[dict(es[0],expected_old_sha256='0'*64)]}),('bool_id',{**batch,'edits':[dict(es[0],factor=True)]}),('noop',{**batch,'edits':[E(cache,0,s['factors'][0]['values'])]})]:
            assert refusal(lambda:B.apply_batch(cache,edit));c[name]+=1
        for name,change in [('raw_output',lambda bad:bad['certificate']['raw_final_table']['values'].append('0')),('edit_binding',lambda bad:bad.update(batch_sha256='0'*64)),('receipt_hash',lambda bad:bad['receipts'][0].update(output_sha256='0'*64)),('metric_value',lambda bad:bad['metrics'].update(rebuilt_nodes=999999))]:
            bad=copy.deepcopy(d);change(bad);assert not B.verify_batch(cache,batch,bad);c[name]+=1
        if not tamper:
            bad=copy.deepcopy(d);bad['metrics']['rebuilt_nodes']=float(bad['metrics']['rebuilt_nodes']);tamper['float_metric_accepted']=B.verify_batch(cache,batch,bad)
            bad=copy.deepcopy(d);i=next(i for i,rec in enumerate(bad['receipts'])if any(inp[0]in (0,1)for inp in rec['inputs']));ii=next(x for x in bad['receipts'][i]['inputs']if x[0]in(0,1));ii[0]=bool(ii[0]);tamper['bool_receipt_id_accepted']=B.verify_batch(cache,batch,bad)
            if tamper['bool_receipt_id_accepted']:
                issued=B.commit_batch(cache,batch,bad);tamper['issued_cache_valid']=B.I.validate_cache(issued)
            bad=copy.deepcopy(d);bad['invalidated_nodes'][0]=float(bad['invalidated_nodes'][0]);tamper['float_invalidated_id_accepted']=B.verify_batch(cache,batch,bad)
    s=dict(semiring='probability',variables={'x':2},factors=[dict(scope=['x'],values=['1','0']),dict(scope=['x'],values=['1','0'])],keep=['x'],normalize=True)
    cache=B.I.prepare(s);old=B.digest(cache)
    es=[E(cache,0,['0','1']),E(cache,1,['0','1'])];batch=dict(expected_cache_sha256=cache['cache_sha256'],edits=es)
    d=B.apply_batch(cache,batch);assert d['certificate']['output']['values']==['0','1']
    assert all(refusal(lambda:B.I.apply_update(cache,e))for e in es)
    bad={**batch,'edits':[E(cache,0,['0','1']),E(cache,1,['1/2','0'])]}
    assert refusal(lambda:B.apply_batch(cache,bad))and B.digest(cache)==old
    c['atomic_positive_partition']+=1;c['atomic_zero_final_refused']+=1
    out=dict(counts=dict(c),typed_tamper=tamper);(P/'PEER_ATOMIC.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
if __name__=='__main__':main()
