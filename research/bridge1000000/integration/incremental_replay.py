"""Actual pinned reference calculations and archived learned posterior controls."""
from pathlib import Path
import sys,json,random,hashlib
from fractions import Fraction as F
P=Path(__file__).parent
root=P.parents[1]
sys.path[:0]=[str(P.parent/'engine'),str(root/'bridge1000/integration'),str(root/'bridge1000/integration/sources'),str(root/'bridge1000/engine')]
import incremental_trace as I
from axiom_gtc.tensor import Tensor,contract
import replay_repositories as old
old.certify=I.L.certify;old.verify=I.L.verify_certificate
rows={}
for name,run in [('AXIOM-GTC',old.gtc),('SCIENTIA-X',old.scientia),('AXIOM-LOOP',old.loop),('APEDP',old.apedp),('MAG-GRAV',old.mag)]:
 rows[name]=run();print(name,len(rows[name]),flush=True)
rng=random.Random(301230);new=[]
for i in range(32):
 m,k,n=2+i%4,2+i//4%4,2+i//16%4
 a=[F(rng.randrange(-8,9),rng.randrange(1,6))for _ in range(m*k)]
 b=[F(rng.randrange(-8,9),rng.randrange(1,6))for _ in range(k*n)]
 c=b[:];c[i%len(c)]+=F(i+1,7)
 spec={'semiring':'rational','variables':{'i':m,'j':k,'l':n},'factors':[{'scope':['i','j'],'values':list(map(str,a))},{'scope':['j','l'],'values':list(map(str,b))}],'keep':['i','l']}
 cache=I.prepare(spec);edit={'factor':1,'expected_old_sha256':I.digest(spec['factors'][1]),'values':list(map(str,c))}
 delta=I.apply_update(cache,edit);assert I.verify_transition(cache,edit,delta)
 assert tuple(map(F,delta['certificate']['output']['values']))==contract(Tensor((m,k),a),Tensor((k,n),c),[1],[0]).data
 new.append({'shape':[m,k,n],'cache_sha256':cache['cache_sha256'],'edit_sha256':I.digest(edit),'metrics':delta['metrics']})
path=root/'bridge1000/model-archived/model-receipt.json';x=json.loads(path.read_text());n=bad=exact_equal=0;worst=0;model=[]
for arm in x['arms']:
 for row in arm['rules']:
  a,b=[[F(str(v)) for v in row[k]] for k in ('left','right')]
  spec={'semiring':'rational','variables':{'word':len(a)},'factors':[{'scope':['word'],'values':list(map(str,a))}],'keep':['word']}
  cache=I.prepare(spec)
  assert list(map(F,cache['certificate']['output']['values']))==a
  if a==b:exact_equal+=1;out=a
  else:
   edit={'factor':0,'expected_old_sha256':I.digest(spec['factors'][0]),'values':list(map(str,b))}
   d=I.apply_update(cache,edit);assert I.verify_transition(cache,edit,d)
   out=list(map(F,d['certificate']['output']['values']));assert out==b
  v=max(map(abs,[i-j for i,j in zip(a,out)]))
  reject=v>F(1,10**10);bad+=reject;n+=1;worst=max(worst,float(v))
  model.append({'arm':arm['identity'],'rule':row['rule'],'max_delta':str(v),'reject_at_1e-10':reject})
out={'scope':'75 prior pinned reference tests; 32 new exact pinned GTC edited contractions; 374 archived learned posterior witness pairs, not fresh inference','reference_counts':{k:len(v)for k,v in rows.items()},'reference_total':sum(map(len,rows.values())),'gtc_incremental':new,'model_pairs':n,'model_rejected':bad,'model_exact_equal':exact_equal,'max_model_delta':worst,'model_source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'model_rows':model}
(P/'incremental-receipt.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k not in ('gtc_incremental','model_rows')},flush=True)
