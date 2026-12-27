"""Frozen fresh structural and negative fixtures; no independent-blind claim."""
import json,random,sys,hashlib,time
from pathlib import Path
from itertools import combinations
from structural_search import Chart,compile_structural,SearchMemory,emit_transform
from parity_portfolio import compile_portfolio
from axiom_loop.quantum import symbolic_reversible_designer_r61 as r61
HERE=Path(__file__).parent

def freeze():
 rng=random.Random(12039117);rows=[]
 for n in (8,16,32,64):
  for family in ('hidden-bilinear','generic-negative'):
   m=n//2;ctrl=list(range(m));tgt=list(range(m,n));ch=Chart(m,m);columns=[0]*len(ch.monos)
   if family=='hidden-bilinear':
    pairs=list(combinations(range(m),2));rng.shuffle(pairs)
    for i,j in pairs[:m]:columns[ch.index[(i,j)]]=1<<rng.randrange(m)
    # Expand an unknown cheap circuit in randomized source coordinates.
    # Source is emitted expanded, not hand-supplied conjugation solution.
    path=[]
    for k in range(min(2*m,20)):
     mode='c' if k%3 else 't';u,v=rng.sample(range(m),2);path.append((mode,u,v));columns=ch.transform(columns,path[-1])
    g=ch.emit(columns,ctrl,tgt)
   else:
    g=[('CCX',0,1,m)] if n<16 else [('CCX',0,1,m),('CCX',m,1,m+1),('CCX',m+1,2,m+2)]
   rows.append({'id':f'{family}-{n}','n':n,'source':g,'family':family})
 d={'schema':'axiom.r12-heldout-fixture/v1','seed':12039117,'rows':rows};p=HERE/'heldout-fixture.json';p.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n');print(hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)

def run():
 f=HERE/'heldout-fixture.json';d=json.loads(f.read_text());rows=[];memory=SearchMemory()
 for x in d['rows']:
  n=x['n'];g=x['source'];t=time.perf_counter();b=r61.synthesize(n,g);b11=compile_portfolio(n,g,b['selected']);base=b11['selected'];bt=time.perf_counter()-t
  s=compile_structural(n,g,base,memory=memory);s.update({'id':x['id'],'source':g,'baseline_s':bt});rows.append(s);print(x['id'],s['status'],s['baseline_metrics']['weighted_cost'],s['selected_metrics']['weighted_cost'],round(s['elapsed_s'],3),flush=True)
  (HERE/'heldout-results.json').write_text(json.dumps({'schema':'axiom.r12-heldout-results/v1','fixture_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'rows':rows},sort_keys=True,indent=2)+'\n')
if __name__=='__main__':freeze() if sys.argv[1]=='freeze' else run()
