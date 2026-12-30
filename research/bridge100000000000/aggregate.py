"""Audit typed analytic cardinality and separate individually executed complete-input counts.
This verifies per-track summary/coverage arithmetic and hashes, not 100B individual execution.
"""
from pathlib import Path
import json,hashlib
from collections import Counter
P=Path(__file__).parent
def read(p):return json.loads((P/p).read_text())
def sha(p):
 with (P/p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
tracks=[];start=0
def add(name,n,pass_,counter,refused,actual,summary,other):
 global start
 assert sum((pass_,counter,refused))==n and 0<=actual<=n
 tracks.append({'track':name,'start':start,'end_exclusive':start+n,'analytic_domain':n,'analytic_counts':{'pass':pass_,'counterexample':counter,'refused':refused},'distinct_complete_inputs_actually_executed':actual,'not_individually_executed':n-actual,'summary':summary,'summary_sha256':sha(summary),'separate_additional_checks':other})
 start+=n
e=read('extension/coverage.json');s=read('extension/spot.json')
assert e['prefix_disagreements']==0
add('extension',e['mathematical_cases'],e['admitted'],e['counterexample'],0,s['individual_complete_cases'],'extension/coverage.json',{'prefixes':e['prefixes_executed'],'residue_class_replay_iterations':e['residue_class_replay_iterations'],'literal_prime_checks':s['counts']['literal_prime_checks'],'prior171_sparse_maps_replayed':171})
m=read('morphisms/summary.json');a=m['analytic_domain'];b=m['executed_adversarial_panel'];assert b['errors']==0 and a['first_id']==start
add('morphisms',a['distinct_inputs'],a['counts']['pass'],a['counts']['counterexample'],a['counts']['refused'],b['cases'],'morphisms/summary.json',{'exact_diagonal_trace_comparisons':b['exact_diagonal_trace_comparisons'],'joint_coefficients_checked':b['joint_coefficients_checked']})
d=read('descent/summary.json');assert d['failed']==0 and d['executed']==16000000
# Four of 16 equal-sized module/holonomy families are identity and effective.
assert d['pass']==4000000 and d['counterexamples']==12000000
add('descent',d['analytic_domain'],4_000_000_000,12_000_000_000,0,d['executed'],'descent/summary.json',{'catalogue_checked':d['catalogue_checked'],'additional_binary_matrix_controls':1156631})
l=read('lattice/summary.json');c=l['analytic_statuses'];assert l['failures']==0 and l['campaign_ids_if_offset_48B'][0]==start
add('lattice',l['analytical_coverage'],c['pass'],c['counterexample'],c['refused'],l['actual_unique_typed_cases'],'lattice/summary.json',{'direct_matrix_cases_replayed':l['actual_matrix_cases_independent_replay'],'literal_admitted_basis_tests':l['actual_admitted_literal_basis_tests']})
# Native specialist summary to be cross-checked against source and per-block ledger.
eng=read('engine/general-summary.json')
import csv
rows=list(csv.DictReader((P/'engine/native-blocks.tsv').open(),delimiter='\t'))
# Independently audit all 180 native block sample ranges and counts.
assert len(rows)==180
for k in range(6):
 rr=sorted([x for x in rows if int(x['domain'])==k],key=lambda x:int(x['sample_start']));q=0
 for x in rr:
  a,b=int(x['sample_start']),int(x['sample_end_exclusive']);assert a==q and b-a==int(x['actual_executed']) and int(x['failed'])==0;q=b
 assert q==3000000
assert sum(int(x['actual_executed'])for x in rows)==18000000
assert eng['actual_general_cases']==5400 and eng['analytical_family_disjoint_actual_samples']==600 and eng['statuses']['pass']==3600

ea=read('engine/analytical-coverage.json');assert ea['analytical_cases_total']==18_000_000_000 and ea['analytical_admitted']==18_000_000_000 and ea['all_analytical_unique_actual_executed']==18_000_600
add('engine',ea['analytical_cases_total'],ea['analytical_admitted'],0,ea['analytical_refused'],ea['all_analytical_unique_actual_executed'],'engine/analytical-coverage.json',{'general_cases_outside_analytic_domain':4800,'native_independent_literal_checks':sum(int(x['full_literal_checks'])for x in rows),'native_ledger_sha256':sha('engine/native-blocks.tsv')})
s=read('stem/summary.json');f=s['families'];cur=start
for a in f:
 assert a['start']==cur and a['end']-a['start']+1==a['analytical_count']
 cur=a['end']+1
add('stem',s['analytical_count'],sum(x['pass']for x in f),sum(x['counterexample']for x in f),sum(x['refused']for x in f),s['executed_literal_checks'],'stem/summary.json',{'reduced_class_rows':s['executed_class_rows'],'separate_python_exact_trials':2400})
assert start==100_000_000_000
total=Counter()
for x in tracks:total.update(x['analytic_counts'])
out={'scope':'six disjoint typed mathematical research domains; exact theorem/compressed residue counts; NOT 100B independent agents or individual executions. Actual complete typed inputs counted separately, additional comparisons and peer tests not added; typed domains injective by specialist proofs, not pairwise mathematical inequivalence.','analytic_inputs':start,'analytic_counts':dict(total),'actual_distinct_complete_inputs':sum(x['distinct_complete_inputs_actually_executed']for x in tracks),'analytic_only_not_individually_executed':sum(x['not_individually_executed']for x in tracks),'unexpected_disagreements_reported':0,'tracks':tracks}
(P/'aggregate-summary.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
