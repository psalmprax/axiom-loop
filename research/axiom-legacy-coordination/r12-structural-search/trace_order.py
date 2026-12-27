"""Frozen empirical first-move prior from exact development traces.

A bounded learned tie/near-tie ordering only; all scores remain exact,
proof and admission unchanged. No model or learned numerical truth.
"""
from pathlib import Path
import hashlib,json,time,math
from structural_search import SearchMemory,compile_structural
HERE=Path(__file__).parent

def iter_traces(row):
 for arm in row['attempts']:
  t=arm.get('trace')
  if isinstance(t,list):yield from t
  elif isinstance(t,dict) and t.get('search'):yield t['search']

def train():
 p=HERE/'results.json';data=json.loads(p.read_text());trainrows=data['rows'][:16];seen=set();count={(m,b):[0,0] for m in 'ct' for b in (-1,0,1)}
 for x in trainrows:
  for t in iter_traces(x):
   if t['signature'] in seen or not t['trace']:continue
   seen.add(t['signature']);first=t['moves'][0] if t['moves'] else None
   for e in t['trace'][0]['examples']:
    m=e['move'][0];b=(e['gain']>0)-(e['gain']<0);z=count[m,b];z[0]+=e['move']==first;z[1]+=1
 # Learn beta-smoothed probabilities for the mode/sign feature. The
 # bonus is constrained to ±3 weighted units, smaller than one CCX,
 # leaving exact structural gain dominant.
 probs={f'{m}:{b}':(k+1)/(n+2) for (m,b),(k,n) in count.items()};mean=sum((k+1) for k,n in count.values())/sum(n+2 for k,n in count.values());bonus={k:max(-3,min(3,round(10*(v-mean)))) for k,v in probs.items()}
 r={'schema':'axiom.r12-trace-order-prior/v1','development_rows':[x['id'] for x in trainrows],'development_receipt_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'count':{f'{m}:{b}':v for (m,b),v in count.items()},'probabilities':probs,'bonus':bonus,'unique_structural_traces':len(seen)};(HERE/'learned-policy.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(r,flush=True);return r

class LearnedMemory(SearchMemory):
 def __init__(self,bonus):super().__init__();self.bonus=bonus
 def search(self,ch,c,**kw):
  old=ch.moves
  def ranked(state,*,top=6):
   candidates,n=old(state,top=2*top)
   def key(z):
    g,m=z;sign=(g>0)-(g<0);b=self.bonus[f'{m[0]}:{sign}'];return (-g-b,-g,m)
   return sorted(candidates,key=key)[:top],n
  ch.moves=ranked
  try:return super().search(ch,c,**kw)
  finally:ch.moves=old

def evaluate():
 policy=json.loads((HERE/'learned-policy.json').read_text());source=json.loads((HERE/'heldout-results.json').read_text());rows=[];memory=LearnedMemory(policy['bonus'])
 for x in source['rows']:
  r=compile_structural(x['n'],x['source'],x['baseline'],memory=memory);r.update({'id':x['id'],'unlearned_metrics':x['selected_metrics'],'unlearned_elapsed_s':x['elapsed_s']});rows.append(r);print(x['id'],x['selected_metrics']['weighted_cost'],r['selected_metrics']['weighted_cost'],flush=True)
 (HERE/'learned-holdout-results.json').write_text(json.dumps({'schema':'axiom.r12-trace-order-holdout/v1','policy_sha256':hashlib.sha256((HERE/'learned-policy.json').read_bytes()).hexdigest(),'heldout_sha256':hashlib.sha256((HERE/'heldout-results.json').read_bytes()).hexdigest(),'rows':rows},sort_keys=True,indent=2)+'\n')
if __name__=='__main__':
 import sys
 train() if sys.argv[1]=='train' else evaluate()
