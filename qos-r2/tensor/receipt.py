from pathlib import Path
import json,hashlib
P=Path(__file__).parent;BASE=P.parent.parent/'qos100k/tensor'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def parse(p):
 d={}
 for line in p.read_text().splitlines():
  xs=line.split()
  if xs[0]=='AMP':continue
  d[xs[0]]={k:(int(v) if v.isdigit()else v)for k,v in zip(xs[1::2],xs[2::2])}
 return d
def run():
 orig=parse(BASE/'large10m/full-run.log');new=parse(P/'run10m.log')
 assert new['FINAL']['passed']==1 and new['FINAL']['wires']==10_000_000 and new['CUTS']['entangled']==9999999
 def t(d,k):return float(d[k]['seconds'])
 timings={k:dict(frozen_seconds=t(orig,k),rank2_seconds=t(new,k))for k in ('BUILD_PRE','BUILD_POST','AMPLITUDE_PRE','AMPLITUDE_POST','NORM','CUTS','SAMPLE')}
 oldtotal=sum(x['frozen_seconds']for x in timings.values());newtotal=sum(x['rank2_seconds']for x in timings.values())
 ind=json.loads((P/'independent-rank2.json').read_text());archive=json.loads((P/'archived100k-replay.json').read_text());assert ind['passed'] and archive['passed']
 paths=['compile_rank2.py','rank2_stream.cpp','verify_rank2.py','replay_100k.py','receipt.py','tables.txt','layout.txt','template-bank.json','tables-receipt.json','independent-tables.json','independent-rank2.json','archived100k-replay.json','run10m.log','run100k.log','run100k-single.log','run100k-fresh.log','README.md']
 result=dict(passed=True,scope='Exact matched source states of frozen 100k and 10M phase circuit. Geometry changes representation, not source gate counts; no unrestricted circuit or quantum hardware claim.',source_hashes={x:sha(P/x)for x in paths},frozen_source_hashes={x:sha(BASE/x)for x in ['exact_mps.py','dense_oracle.py','large10m/compile_tables.py','large10m/verify_tables.py','large10m/full-run.log','benchmark-100k.json']},frozen_independent_oracle_sha256=sha(BASE.parent/'audit/tensor10m_audit.py'),baseline_frozen=orig,new_rank2=new,timings=timings,total_matched_stages_seconds=dict(old=oldtotal,new=newtotal,ratio=oldtotal/newtotal),source_gates_unchanged=29999998,minimum_max_bond=2,independent=ind,archived100k=archive,raw_10m_measurement_sha256=sha(P/'sample10m.bin'),raw_10m_rank2_state_ids_sha256=sha(P/'sample10m.bin.state_ids'))
 (P/'receipt-rank2.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result['total_matched_stages_seconds'])
if __name__=='__main__':run()
