"""Recompute exact monotone integer binomial tails for the selected geometry."""
from pathlib import Path
import json
from search import S,P0,ceil
P=Path(__file__).parent
def run():
 r=json.loads((P/'search.json').read_text());q=ceil(P0.numerator*S,P0.denominator);vals=[]
 for c in r['selected']['types']:
  n,t=c['n'],c['t'];den=S**n;term=(S-q)**n;low=term
  for w in range(t):
   term,rest=divmod(term*(n-w)*q,(w+1)*(S-q));assert rest==0;low+=term
  q=ceil((den-low)*S,den);vals.append(q)
 out=dict(passed=True,scale=S,eff_p=str(P0),layer_upper_scaled=vals,joint_scaled=2*r['selected']['blocks']*q,scope='Actual exact integer binomial tails rounded upward at each layer for selected candidate, all padded whole blocks both axes.')
 assert out['joint_scaled']*10**13<=S and out['joint_scaled']<=r['selected']['joint_scaled']
 (P/'refined-tail.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');return out
if __name__=='__main__':run()
