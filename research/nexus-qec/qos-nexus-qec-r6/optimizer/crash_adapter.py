"""Deterministic crash/fresh rollback control, not a physical experiment."""
import hashlib,json,os
from pathlib import Path
def baseline_config():return {'v':0}
def generate(i,inc):return [{'v':1}]if i==0 else []
def evaluate(c,seed,out):
 v=c['v'];p=Path(out)
 if v==1 and seed==202701030701 and p.name.startswith('1-'):
  (p/'partial.txt').write_text('interrupted, never committed');os._exit(74)
 f=7+v if seed==202701039901 else 7-v
 x={'v':v,'seed':seed,'f':f};(p/'r.json').write_text(json.dumps(x))
 return {'scope':'crash fixture','empirical_error':{'fails':f,'shots':10},'resources':{'cost':10-v},'artifacts':{'r.json':hashlib.sha256((p/'r.json').read_bytes()).hexdigest()}}
def verify(c,seed,r,out):
 v=c['v'];f=7+v if seed==202701039901 else 7-v
 return json.loads((Path(out)/'r.json').read_text())=={'v':v,'seed':seed,'f':f} and r['empirical_error']=={'fails':f,'shots':10} and r['resources']=={'cost':10-v}
