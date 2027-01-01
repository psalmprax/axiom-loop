"""Matched serial/parallel native R3 template and exact compact 10M tile study."""
from pathlib import Path
import json,sys,time,hashlib
from parallel_pass import *
P=Path(__file__).parent
BASE=ROOT/'qos-r3/program/results/stable10m'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 program=json.loads((BASE/'program.json').read_text());patterns=program['layout']['pattern'];record=[];pool={}
 for h in sorted(set(patterns)):
  f=BASE/(h+'.json');c=json.loads(f.read_text());require(digest(c)==h,'actual frozen template mismatch')
  a=run(c,workers=1);b=run(c,workers=4)
  require(a['circuit']==b['circuit'],'non-deterministic worker merge');require(a['receipt']['owner_proof_sha256']==b['receipt']['owner_proof_sha256'],'owner proofs differ')
  r=dict(source_template=h,source_file_sha256=sha(f),serial=a['receipt'],parallel=b['receipt'],identical_candidates=True,wall_ratio=a['receipt']['wall_seconds']/b['receipt']['wall_seconds'],worker_ratio=a['receipt']['worker_seconds']/b['receipt']['worker_seconds'])
  pool[h]=b['circuit'];record.append(r);print(json.dumps(dict(source=h,before=r['serial']['source_metric'],after=r['parallel']['candidate_metric'],owners=r['parallel']['owners'],serial_seconds=r['serial']['wall_seconds'],parallel_seconds=r['parallel']['wall_seconds'],actual_processes=r['parallel']['actual_worker_processes']),sort_keys=True),flush=True)
  dest=P/'output';dest.mkdir(exist_ok=True)
  if b['circuit']!=c:(dest/(digest(b['circuit'])+'.json')).write_text(json.dumps(b['circuit'],sort_keys=True,separators=(',',':')))
 # Original compact program maps disjoint offset tiles. Scope proof for 10M
 # is exact composition of independently checked templates, not gate execution.
 total=0;counts=Counter();new=Counter();old=Counter();tiles=[]
 for tile in program['tiles']:
  h=tile['template_sha256'];n=tile['width'];require(tile['offset']==total and h in pool and pool[h]['qubits']==n,'tile offset/support mismatch')
  total+=n;counts[h]+=1;old.update(next(r['serial']['source_metric']for r in record if r['source_template']==h));new.update(metric(pool[h]))
  tiles.append(dict(offset=tile['offset'],width=n,source_template=h,candidate_template=digest(pool[h])))
 require(total==10000000 and dict(old)==program['metrics']['after'],'10M source accounting mismatch')
 result=dict(passed=True,source_pins=PINS,source_program_sha256=sha(BASE/'program.json'),actual_template_runs=record,compact_10m=dict(width=total,templates=len(pool),tiles=len(tiles),before=dict(old),after=dict(new),counts=dict(counts),offsets_sha256=digest(tiles),actual_literal_10m_execution=False,scope='exact disjoint template composition; actual 2 template circuits executed by classical optimizer, 100 tiles checked for nonoverlap and counts; not 10M quantum run'),pass_source_sha256=sha(P/'parallel_pass.py'))
 (P/'receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(json.dumps(result['compact_10m'],indent=2),flush=True)
if __name__=='__main__':main()
