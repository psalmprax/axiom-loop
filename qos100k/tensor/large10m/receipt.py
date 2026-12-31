"""Bind actual streamed 10M state/measurement artifacts and independent audits."""
from pathlib import Path
import hashlib,json,numpy as np
P=Path(__file__).parent

def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fields(s):
 x=s.split();return {x[i]:int(x[i+1])if x[i+1].lstrip('-').isdigit()else x[i+1]for i in range(0,len(x),2)}
def run():
 lines=(P/'full-run.log').read_text().splitlines();d={};amps=[]
 for l in lines:
  k,v=l.split(' ',1)
  if k=='AMP':label,v=v.split(' ',1);amps.append({'stage':label,**fields(v)})
  else:d[k]=fields(v)
 tables=json.loads((P/'tables-receipt.json').read_text());tb=json.loads((P/'independent-tables.json').read_text());bank=json.loads((P/'template-bank.json').read_text());auditfile=P.parent.parent/'audit/tensor10m-independent.json';audit=json.loads(auditfile.read_text());n=10000000;k=n//3
 assert d['FINAL']['passed']==1 and d['FINAL']['gate_total']==29999998 and d['FINAL']['nonclifford']==6666666 and d['FINAL']['wires']==n
 assert d['FINAL']['amplitude_visits']==3*n and d['FINAL']['right_visits']==n and d['FINAL']['left_visits']==d['FINAL']['cut_visits']==n-1 and d['FINAL']['measurement_visits']==n and d['FINAL']['atomic_refusal']==1
 assert d['NORM']['exact']==1 and d['CUTS']['entangled']==n-1 and d['SAMPLE']['bits']==n and d['SAMPLE']['nonuniform']==k and d['FINAL']['peak_rss_bytes']<2*1024**3
 assert amps[0]['phase']==0 and amps[1]['phase']==5 and amps[2]['F_exponent']==k
 assert len(amps)==3 and all(2*x['local_denom_exponent']==x['sqrt2_exponent']+n+(2*k if x['stage']=='postH'else 0)for x in amps)
 assert tables['passed'] and tb['passed'] and sha(P/'tables.txt')==tables['tables_sha256'] and sha(P/'template-bank.json')==tables['template_bank_sha256']
 raw=P/'full-measurement.bin';ids=P/'full-measurement.bin.state_ids';h=sha(raw);assert raw.stat().st_size==ids.stat().st_size==n and audit['passed']and audit['actual_bytes_verified']==n and audit['sha256']==h and audit['random_bits']==d['SAMPLE']['random_bits'] and audit['measurement_ones']==d['SAMPLE']['ones'] and audit['conditional_nonuniform']==k
 # Actual exported full state site IDs, every adjacent contraction dimension verified.
 v=np.fromfile(ids,dtype=np.uint8);t=bank['tensors'];assert len(v)==n and int(v.max())<len(t);dl=np.array([x['dl']for x in t],dtype=np.uint8)[v];dr=np.array([x['dr']for x in t],dtype=np.uint8)[v];assert dl[0]==dr[-1]==1 and np.array_equal(dr[:-1],dl[1:]) and np.all(dr[:-1]>=2) and int(dr.max())==4
 source_names=['compile_tables.py','verify_tables.py','stream_tables.cpp','receipt.py','tables.txt','template-bank.json','tables-receipt.json','independent-tables.json','full-run.log'];z=dict(passed=True,scope='Actual exact 10M connected non-Clifford bounded-bond MPS, finite exact tensor/transfer memoization, per-physical-site gate updates and full-wire contractions/sampling; post-H interference independently checked. No arbitrary/physical 10M quantum claim.',sources=[dict(path=x,sha256=sha(P/x))for x in source_names],actual=d,amplitudes=amps,postH_zero_amplitude='(1+sqrt(2)+i)^(3333333)/2^8333333',tables=tables,independent_table_verification=tb,independent_transcript=dict(sha256=sha(auditfile),receipt=audit),measurement_artifact=dict(bytes=n,sha256=h,encoding='one uint8 bit per wire, physical order'),state_artifact=dict(bytes=n,sha256=sha(ids),encoding='one uint8 exact local tensor template ID per physical wire, with template-bank.json',template_frequency=np.bincount(v,minlength=len(t)).tolist(),independently_checked_adjacent_bonds=n-1,max_bond=4),raw_artifacts_not_in_source_control=True)
 (P/'receipt-10m.json').write_text(json.dumps(z,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in z.items()if k in('passed','scope','measurement_artifact','state_artifact')});return z
if __name__=='__main__':run()
