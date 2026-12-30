"""Actual pinned reference source and new general batch correctness tests."""
import json,sys,random,copy
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).parent;R=P.parents[1]
sys.path[:0]=[str(R/'bridge1000/integration'),str(R/'bridge1000/integration/sources'),str(P)]
import atomic_batch as B
from axiom_gtc.tensor import Tensor,contract
import replay_repositories as old
old.certify=B.L.certify;old.verify=B.L.verify_certificate
def E(cache,i,vals):return {'factor':i,'expected_old_sha256':B.digest(cache['spec']['factors'][i]),'values':vals}
def check(cache,es):
 b={'expected_cache_sha256':cache['cache_sha256'],'edits':es};d=B.apply_batch(cache,b);assert B.verify_batch(cache,b,d)
 new=B.commit_batch(cache,b,d);assert B.I.validate_cache(new)
 # reverse batch list has a different receipt binding but same final input, output and DAG.
 rev={**b,'edits':es[::-1]};r=B.apply_batch(cache,rev);assert B.verify_batch(cache,rev,r)and r['certificate']==d['certificate']
 bad=copy.deepcopy(d);bad['metrics']['rebuilt_nodes']+=1;assert not B.verify_batch(cache,b,bad)
 return b,d,new
def main():
 rows={}
 for name,run in [('AXIOM-GTC',old.gtc),('SCIENTIA-X',old.scientia),('AXIOM-LOOP',old.loop),('APEDP',old.apedp),('MAG-GRAV',old.mag)]:
  rows[name]=run()
 rng=random.Random(301230);results=[]
 for i in range(64):
  m,k,n=2+i%4,2+i//4%4,2+i//16%4
  a=[F(rng.randrange(-8,9),rng.randrange(1,6))for _ in range(m*k)];b=[F(rng.randrange(-8,9),rng.randrange(1,6))for _ in range(k*n)]
  c=a[:];d=b[:];c[i%len(c)]+=F(i+1,7);d[i%len(d)]-=F(i+1,11)
  spec={'semiring':'rational','variables':{'i':m,'j':k,'l':n},'factors':[{'scope':['i','j'],'values':list(map(str,a))},{'scope':['j','l'],'values':list(map(str,b))}],'keep':['i','l']}
  cache=B.I.prepare(spec);batch,delta,new=check(cache,[E(cache,0,list(map(str,c))),E(cache,1,list(map(str,d)))])
  assert tuple(map(F,delta['certificate']['output']['values']))==contract(Tensor((m,k),c),Tensor((k,n),d),[1],[0]).data
  try:B.apply_batch(new,batch);raise AssertionError('stale accepted')
  except B.Refused:pass
  results.append({'shape':[m,k,n],'batch_sha':B.digest(batch),'metrics':delta['metrics']})
 # Nontrivial atomic normalized probability edit: individual intermediates have zero partition,
 # complete final state valid. This violates naive sequential acceptance equivalence.
 s={'semiring':'probability','variables':{'x':2},'factors':[{'scope':['x'],'values':['1','0']},{'scope':['x'],'values':['1','0']}],'keep':['x'],'normalize':True}
 cache=B.I.prepare(s);es=[E(cache,0,['0','1']),E(cache,1,['0','1'])];failed=0
 for e in es:
  try:B.I.apply_update(cache,e);raise AssertionError('zero partition accepted')
  except B.Refused:failed+=1
 batch,delta,new=check(cache,es);assert delta['certificate']['output']['values']==['0','1']and failed==2
 dup={**batch,'edits':[es[0],es[0]]}
 try:B.apply_batch(cache,dup);raise AssertionError('duplicate accepted')
 except B.Refused:pass
 output={'scope':'actual pinned narrow references and general exact atomic batch implementation; no production promotion','reference_counts':{k:len(v)for k,v in rows.items()},'reference_total':sum(map(len,rows.values())),'gtc_two_factor_contractions':len(results),'exact_atomic_nonsequential_probability_witness':True,'zero_partition_sequential_refusals':failed,'duplicated_edit_refused':True,'rows':results}
 (P/'atomic-receipt.json').write_text(json.dumps(output,indent=2));print({k:v for k,v in output.items()if k!='rows'})
if __name__=='__main__':main()
