"""Audit-only deterministic fixture, never a quantum experiment."""
import json,hashlib
from pathlib import Path
def canonical_config(c):return {'level':int(c['level'])}
def baseline_config():return {'level':3}
def generate(round,incumbent):
 if incumbent is None:return [baseline_config()]
 k=incumbent['level'];return [{'level':k},{'level':max(1,k-1)},{'level':max(1,k-1)}]
def result(c,seed,out,write):
    a={'level':c['level'],'seed':seed,'synthetic':True};data=json.dumps(a,sort_keys=True).encode();p=Path(out)/'fixture.json'
    if write:p.write_bytes(data)
    elif not p.is_file()or p.read_bytes()!=data:return None
    h=hashlib.sha256(data).hexdigest()
    return {'scope':'synthetic_test_only','contract':{'model':'synthetic','rounds':1,'basis':'both'},'empirical_error':{'fails':c['level'],'shots':100},'strata':{'heldout':{'fails':c['level'],'shots':100}},'resources':{'operations':c['level']+5},'artifacts':{'fixture.json':h}}
def evaluate(c,seed,out):return result(c,seed,out,True)
def verify(c,seed,r,out):return r==result(c,seed,out,False)
