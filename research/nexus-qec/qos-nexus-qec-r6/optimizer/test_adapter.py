"""Small deterministic test fixture; not a QEC experiment."""
import json,hashlib
from pathlib import Path
def baseline_config():return {'v':0}
def canonical_config(c):return {'v':int(c['v'])}
def generate(i,inc):
 if i==0:return [{'v':1},{'v':2},{'v':1}]
 if i==1:return [{'v':3},{'v':4}]
 return [{'v':3}]
def evaluate(c,seed,out):
 v=c['v'];x={'v':v,'seed':seed,'f':10-v}
 p=Path(out)/'data.json';p.write_text(json.dumps(x))
 # v2 malicious forged counters despite valid artifact hash; v4 cost tradeoff.
 return {'scope':'fixture same contract','empirical_error':{'fails':0 if v==2 else x['f'],'shots':100},'resources':{'cost':20-v if v!=4 else 100},'artifacts':{'data.json':hashlib.sha256(p.read_bytes()).hexdigest()}}
def verify(c,seed,r,out):
 x=json.loads((Path(out)/'data.json').read_text());v=c['v']
 return x=={'v':v,'seed':seed,'f':10-v} and r['empirical_error']=={'fails':10-v,'shots':100} and r['resources']=={'cost':20-v if v!=4 else 100}
