"""Actual pinned reference source and structural factorization route, independent GTC tensors."""
from pathlib import Path
import sys,json,random,copy
from fractions import Fraction as F
P=Path(__file__).parent;R=P.parents[1]
sys.path[:0]=[str(P.parent/'engine'),str(R/'bridge1000/integration'),str(R/'bridge1000/integration/sources'),str(R/'bridge1000000/engine')]
import structural_replan as B
from axiom_gtc.tensor import Tensor,contract
import replay_repositories as old
# Existing source integration checks retain their original verified finite local proof API.
from base_local_trace import certify,verify_certificate
old.certify=certify;old.verify=verify_certificate
def main():
 rows={}
 for name,run in [('AXIOM-GTC',old.gtc),('SCIENTIA-X',old.scientia),('AXIOM-LOOP',old.loop),('APEDP',old.apedp),('MAG-GRAV',old.mag)]:rows[name]=run()
 rng=random.Random(3012301157);results=[]
 for i in range(64):
  m,j,l,k=2+i%4,2+i//4%4,2+i//16%4,2+i%3
  a=[F(rng.randrange(-7,8),rng.randrange(1,6))for _ in range(m*j)]
  x=[F(rng.randrange(-7,8),rng.randrange(1,6))for _ in range(j*k)]
  y=[F(rng.randrange(-7,8),rng.randrange(1,6))for _ in range(k*l)]
  b=contract(Tensor((j,k),x),Tensor((k,l),y),[1],[0]).data
  spec={'semiring':'rational','variables':{'i':m,'j':j,'l':l,'k':k},'factors':[{'scope':['i','j'],'values':list(map(str,a))},{'scope':['j','l'],'values':list(map(str,b))},{'scope':['k'],'values':['1']+['0']*(k-1)}],'keep':['i','l'],'normalize':False}
  cache=B.prepare(spec,['k','j'])
  tx={'expected_cache_sha256':cache['cache_sha256'],'ops':[{'kind':'replace','index':1,'expected_old_sha256':B.digest(spec['factors'][1]),'factor':{'scope':['j','k'],'values':list(map(str,x))}},{'kind':'delete','index':2,'expected_old_sha256':B.digest(spec['factors'][2])},{'kind':'insert','position':2,'factor':{'scope':['k','l'],'values':list(map(str,y))}}],'new_order':['j','k']}
  d=B.update(cache,tx);assert B.verify_update(cache,tx,d);new=B.commit(cache,tx,d);assert B.validate(new)
  want=contract(contract(Tensor((m,j),a),Tensor((j,k),x),[1],[0]),Tensor((k,l),y),[1],[0]).data
  assert tuple(map(F,d['proof']['output']['values']))==want==tuple(map(F,cache['proof']['output']['values']))
  assert B.direct_oracle(d['target_spec'])==d['proof']['output']
  bad=copy.deepcopy(d);bad['proof']['metrics']['nodes']+=1;assert not B.verify_update(cache,tx,bad)
  results.append({'shape':[m,j,k,l],'transaction_sha256':B.digest(tx),'metrics':d['proof']['metrics'],'exact_source_preserved':True})
 out={'scope':'75 prior exact pinned reference checks and 64 new actual AXIOM-GTC contraction factorization structural transactions; source equivalence and exact independent global oracle, not measured production speed','reference_counts':{k:len(v)for k,v in rows.items()},'reference_total':sum(map(len,rows.values())),'gtc_structural_factorization':len(results),'rows':results}
 (P/'structural-receipt.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k!='rows'},flush=True)
if __name__=='__main__':main()
