"""Audit compressed analytical cardinality, actual native ledgers, generic witnesses and type tampering."""
from structural_replan import *
from general_cases import analytical,analyt_tx,same_fresh_tables
from pathlib import Path
from copy import deepcopy
from collections import Counter
import json,csv,hashlib
P=Path(__file__).parent
def main():
 rows=list(csv.DictReader((P/'native-blocks.tsv').open(),delimiter='\t'));assert len(rows)==180
 native=Counter();domains=[Counter()for _ in range(6)]
 for j,r in enumerate(rows):
  d=j//30;a=(j%30)*100000;b=a+100000;assert [int(r[k])for k in ('domain','sample_start','sample_end_exclusive')]==[d,a,b]
  assert int(r['actual_executed'])==100000 and int(r['failed'])==0
  checks=(b-1)//1024-(a-1)//1024;assert int(r['full_literal_checks'])==2*checks and int(r['hostile_scope_refused'])==checks
  assert [int(r[k])for k in ('reused_nodes','rebuilt_nodes','fresh_work','rebuilt_work')]==[500000,400000,3700000,1900000]
  assert all(0<=int(r[k],16)<2**64 for k in ('input_checksum','output_checksum'))
  for k in ('actual_executed','failed','full_literal_checks','hostile_scope_refused','reused_nodes','rebuilt_nodes','fresh_work','rebuilt_work'):
   native[k]+=int(r[k]);domains[d][k]+=int(r[k])
 assert native['actual_executed']==18000000
 # Compressed exact cardinality by high 16-bit prefixes; no expansion of these classes.
 q,z=divmod(3000000000,65536);assert q==45776 and z==24064 and q*65536+z==3000000000
 assert q<65536 and 0<z<65536 and 3000000000<2**32
 counts=[q*65536+z]*6;assert sum(counts)==18000000000
 classes={'domain_tags':list(DOMAINS),'parameter_interval_per_domain':[0,3000000000],'full_prefix_classes_per_domain':q,'low_assignments_per_full_class':65536,'partial_prefix_index':q,'partial_low_interval':[0,z],'full_classes_total':6*q,'partial_classes_total':6,'analytical_cases_total':sum(counts),'analytical_admitted':sum(counts),'analytical_refused':0,'analytical_failed':0,'not_individually_executed':sum(counts)-18000600,'native_sample_pattern':'i=1000k, k=0..2999999; last i=2999999999','additional_analytical_general_samples':'i=29999*j*1000+1, j=0..99 per domain','native_actual_samples':18000000,'generic_actual_analytical_samples':600,'all_analytical_unique_actual_executed':18000600}
 (P/'analytical-coverage.json').write_text(json.dumps(classes,indent=2)+'\n')
 raw=(P/'general-cases.jsonl').read_bytes();gs=json.loads((P/'general-summary.json').read_text());assert hashlib.sha256(raw).hexdigest()==gs['cases_sha256'];gr=[json.loads(l)for l in raw.splitlines()];assert len(gr)==len({r['input_sha256']for r in gr})==5400
 counts=Counter(r['status']for r in gr);assert dict(counts)==gs['statuses']
 analytical_seen={ (r['domain'],r['analytical_parameter'])for r in gr if r['family']=='analytical_family'}
 assert len(analytical_seen)==600 and all(i%1000==1 and i!=2999999999 and 0<=i<3000000000 for _,i in analytical_seen)
 # Independently replay all complete general witnesses and canonical typed metadata corruption.
 examples=json.loads((P/'general-examples.json').read_text());assert len(examples)==18
 for e in examples:
  c=e['baseline'];tx=e['input']['transaction'];delta=e['delta'];assert validate(c)and verify_update(c,tx,delta)
  fresh=build(delta['target_spec'],delta['proof']['order'],independent=True,cap=delta['proof']['cap']);assert same_fresh_tables(fresh,delta['proof'])and direct_oracle(delta['target_spec'])==fresh['output']
  assert validate(commit(c,tx,delta))
 checks=0
 # Metadata substitutions that compare equal in Python must still fail via typed canonical equality.
 s,o=analytical('counting',123456789);c=prepare(s,o);tx=analyt_tx(c);d=update(c,tx);assert verify_update(c,tx,d)
 for path in ('cap','id','local_assignments','take','values'):
  bad=deepcopy(c)
  if path=='cap':bad['proof']['cap']=float(bad['proof']['cap'])
  if path=='id':bad['proof']['nodes'][0]['id']=float(bad['proof']['nodes'][0]['id'])
  if path=='local_assignments':bad['proof']['nodes'][0]['local_assignments']=float(bad['proof']['nodes'][0]['local_assignments'])
  if path=='take':bad['proof']['nodes'][0]['take'][0]=False # original factor0 ID
  if path=='values':bad['proof']['nodes'][0]['table']['values'][0]=float(bad['proof']['nodes'][0]['table']['values'][0])
  bad['cache_sha256']=digest({'spec':bad['spec'],'proof':bad['proof']});assert not validate(bad);checks+=1
 for path in ('cap','id','local_assignments','take','values','reuse','metrics'):
  bad=deepcopy(d)
  if path=='cap':bad['proof']['cap']=float(bad['proof']['cap'])
  if path=='id':bad['proof']['nodes'][0]['id']=float(bad['proof']['nodes'][0]['id'])
  if path=='local_assignments':bad['proof']['nodes'][0]['local_assignments']=float(bad['proof']['nodes'][0]['local_assignments'])
  if path=='take':bad['proof']['nodes'][0]['take'][0]=False
  if path=='values':bad['proof']['nodes'][0]['table']['values'][0]=float(bad['proof']['nodes'][0]['table']['values'][0])
  if path=='reuse':bad['proof']['nodes'][0]['reused_old_id']=float(bad['proof']['nodes'][0]['reused_old_id'])
  if path=='metrics':bad['proof']['metrics']['nodes']=float(bad['proof']['metrics']['nodes'])
  assert not verify_update(c,tx,bad)
  try:commit(c,tx,bad)
  except Refused:pass
  else:raise AssertionError
  checks+=1
 # Check direct Boolean/counting typed table payload, including equality of True and 1.
 s={'semiring':'counting','variables':{'x':1},'factors':[{'scope':['x'],'values':[1]}],'keep':[],'normalize':False}
 c=prepare(s,['x']);bad=deepcopy(c);bad['proof']['nodes'][0]['table']['values'][0]=True;bad['cache_sha256']=digest({'spec':s,'proof':bad['proof']});assert not validate(bad);checks+=1
 audit={'native_blocks':len(rows),'native_actual':dict(native),'native_unique_actual_samples':18000000,'analytical':classes,'general_actual_cases':5400,'general_statuses':dict(counts),'general_examples_replayed':len(examples),'type_sensitive_metadata_tamper_checks':checks,'combined_unique_actual_cases':18005400,'native_ledger_sha256':hashlib.sha256((P/'native-blocks.tsv').read_bytes()).hexdigest(),'general_cases_sha256':gs['cases_sha256']}
 (P/'audit.json').write_text(json.dumps(audit,indent=2)+'\n');print({k:v for k,v in audit.items()if k!='analytical'},flush=True)
if __name__=='__main__':main()
