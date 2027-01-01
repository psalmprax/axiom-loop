"""Exact logical quotient representative shortening (stabilizer gauge)."""
from pathlib import Path
import json,itertools,hashlib
from matrices import check,rank,compose
P=Path(__file__).parent
def run():
 orig=json.loads((P/'matrices.json').read_text());base={};summary=[]
 for name,c in orig['base'].items():
  z=dict(c);visits=0;axes=[]
  for key,stab in [('lx','sx'),('lz','sz')]:
   S=c[stab];old=c[key]
   if name.startswith('H'):
    # Full exact stabilizer coset; no combinatorial extrapolation.
    space=[0]
    for s in S:space += [x^s for x in space]
    new=[]
    for v in old:
     w=min((v^x for x in space),key=lambda q:(q.bit_count(),q));new.append(w);visits+=len(space)
    mode='exhaustive_coset_minimum'
   else:
    # Bounded deterministic pair stabilizer descent; every move preserves quotient.
    steps=[0]+S+[a^b for a,b in itertools.combinations(S,2)];new=[]
    for v in old:
     w=v
     for _ in range(len(S)):
      q=min((w^x for x in steps),key=lambda q:(q.bit_count(),q));visits+=len(steps)
      if q.bit_count()>=w.bit_count():break
      w=q
     new.append(w)
    mode='pair_descent_bounded'
   assert all(rank(S+[a^b])==len(S)for a,b in zip(old,new))
   z[key]=new;axes.append(dict(axis=key,mode=mode,old_sum=sum(x.bit_count()for x in old),new_sum=sum(x.bit_count()for x in new),old_max=max(x.bit_count()for x in old),new_max=max(x.bit_count()for x in new)))
  z['independent_checks']=check(z);base[name]=z;summary.append(dict(name=name,actual_coset_visits=visits,axes=axes))
 out=dict(passed=True,source_matrix_sha256=hashlib.sha256((P/'matrices.json').read_bytes()).hexdigest(),base=base,actual_coset_visits=sum(x['actual_coset_visits']for x in summary),summary=summary,explicit_small_combinations=[compose(base['H3'],base['H5']),compose(base['H3'],base['GTC-k16'])],scope='Exact stabilizer quotient gauge equivalence and pair preservation; complete minimum-weight logical cosets for Hamming families only, bounded GTC pair descent. No code change/rate or distance improvement.')
 (P/'gauged-matrices.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(summary)
if __name__=='__main__':run()
