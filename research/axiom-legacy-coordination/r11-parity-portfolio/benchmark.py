import json,sys,random,time,hashlib
from pathlib import Path
from parity_portfolio import compile_portfolio,digest
from axiom_loop.quantum import symbolic_reversible_designer_r61 as r61
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
HERE=Path(__file__).parent

def freeze(repo,out):
 b=repo/'docs/evidence';r=[];used={'fanout_16_671601_0','fanout_32_673201_0','fanout_64_676401_0','fanout_128_6712801_0'}
 p=b/'fanout-r61-independent/fanout-r61-final-results.json';h=hashlib.sha256(p.read_bytes()).hexdigest()
 for x in json.loads(p.read_text())['rows']:
  if x['id'] not in used:r.append({'id':x['id'],'n':x['n'],'source':x['source_gates'],'incumbent':x['selected_gates'],'origin':p.name,'origin_sha256':h})
 # Fresh predeclared constructed families: overlapping target basis vectors,
 # explicit surrounding affine transforms and controls, plus no-overlap negative.
 rng=random.Random(11023019)
 for n in (16,32,64,128):
  for family in ('overlap','disjoint','affine_hidden'):
   m=n//2;g=[];pairs=list(__import__('itertools').combinations(range(m),2));rng.shuffle(pairs);count=min(len(pairs),2*m);pairs=pairs[:count]
   if family=='disjoint':
    g=[('CCX',*p,m+(k%m)) for k,p in enumerate(pairs)]
   else:
    # target coefficient words are parity superpositions, not repeated masks;
    # use local triangular sparse mixing with variable weights and shared terms.
    cols=[(1<<j)|(1<<((j+1)%m))|(1<<((j+2)%m)) for j in range(m)]
    for k,p in enumerate(pairs):
     chosen=rng.sample(range(m),2);mask=cols[chosen[0]]^cols[chosen[1]]
     g.extend(('CCX',*p,m+j) for j in range(m) if mask>>j&1)
    if family=='affine_hidden':
     prefix=[('CX',*rng.sample(range(n),2)) for _ in range(m)]
     g=prefix+g+prefix[::-1]
   r.append({'id':f'fresh-{n}-{family}','n':n,'source':g,'origin':'predeclared synthetic','incumbent':None})
 d={'schema':'axiom.r11-parity-fixture/v1','seed':11023019,'rows':r,'policy':'archived R6.1 for previously independent artifacts; run R6.1 live on fresh structures, include measured compilation cost; strict weighted and CCX nonincrease'};out.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print('fixture',hashlib.sha256(out.read_bytes()).hexdigest(),len(r),flush=True)

def run(fixture,out):
 d=json.loads(fixture.read_text());rows=[]
 for x in d['rows']:
  n=x['n'];g=x['source'];b=x['incumbent'];t=time.perf_counter()
  if b is None:
   p=r61.synthesize(n,g);b=p['selected']
  base_time=time.perf_counter()-t
  s=compile_portfolio(n,g,b);s.update({'id':x['id'],'origin':x['origin'],'source':g,'baseline_live_s':base_time if x['incumbent'] is None else None});rows.append(s)
  print(x['id'],s['status'],s['baseline_metrics']['weighted_cost'],s['selected_metrics']['weighted_cost'],round(s['total_s'],2),flush=True)
  out.write_text(json.dumps({'schema':'axiom.r11-parity-results/v1','fixture_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),'rows':rows},sort_keys=True,indent=2)+'\n')
if __name__=='__main__':
 if sys.argv[1]=='freeze':freeze(Path(sys.argv[2]),HERE/'fixture.json')
 else:run(HERE/'fixture.json',HERE/'results.json')
