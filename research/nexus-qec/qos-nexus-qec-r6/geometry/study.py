"""Frozen matched two-lane same-distance topology holdout; no optimizer reuse."""
from adapter import evaluate,P,cfg,canonical
import json,hashlib,time
from lattice import Geometry

def catalogue():
 # Actual bounded HNF enumeration, independent of stochastic outcomes.
 valid=0;bad=0;best={}
 for w in range(2,102,2):
  for h in range(1,101//w+1):
   for s in range(h%2,w,2):
    try:g=Geometry(w,h,s);valid+=1
    except ValueError:bad+=1;continue
    d=min(g.distance);best.setdefault(d,[]).append((g.n,w,h,s))
 return dict(actual_valid=valid,actual_rejected=bad,minimal_area_by_distance={str(d):min(v)[0]for d,v in best.items()},all_minimizers={str(d):[z for z in v if z[0]==min(v)[0]]for d,v in best.items()},scope='Actual exact parity-preserving HNF lattice enumeration under area<=101; no universal geometry minimum claim.')
def run():
 cat=catalogue();(P/'catalogue.json').write_bytes(canonical(cat)+b'\n');print(cat,flush=True)
 rows=[];seed=777606;shots=32000
 for d in (5,7):
  for c in [dict(kind='planar_pair',d=d,rounds=8,shots=shots),dict(cfg(d*d+1,1,d),shots=shots)]:
   path=P/'study-output'/f'{d}-{c["kind"]}';r=evaluate(c,seed,path);rows.append(r);print(d,c['kind'],r['empirical_error'],r['strata'],r['resources'],flush=True)
   (P/'study.json').write_text(json.dumps(dict(passed=len(rows)==4,scope='Frozen same-distance two-lane terminal memories with native identical R5 categorical gate/idle/reset/readout model, same 8 rounds and seed, independent samples. Two independent planar blocks compared to one shared periodic block; no false IID assumption between periodic lanes. Empirical only.',rows=rows),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
