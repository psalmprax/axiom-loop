import json,hashlib
from pathlib import Path
from fractions import Fraction as F
D=Path(__file__).parent
def read(n):return json.loads((D/n).read_text())
def sha(n):return hashlib.sha256((D/n).read_bytes()).hexdigest()
c=read('certificate.json');ref=read('refined-certificate.json');q=F(**c['joint_upper'])
assert q<=F(1,10**23)
pilots=[];decodes=[]
for b in 'xz':
 p=read(f'pilot-{b}.json');d=read(f'pilot-decode-{b}.json');assert p['shots']==521985 and p['inner_errors']==0 and d['outer_errors']==0 and d['control_corrected_errors']==1805
 assert p['residual_sha256']==sha(f'pilot-{b}-errors.bin');pilots.append(p);decodes.append(d)
files=['search.py','search.json','composition.py','certificate.json','pilot.py','pilot_decode.cpp','inner_bch_decode.cpp','test_composition.py','tests.log','refine.py','refined-certificate.json','refined.log']
files+=[p.name for p in D.glob('n*-matrix.json')]+[p.name for p in D.glob('n*-decoder.txt')]+[p.name for p in D.glob('pilot-*.json')]+[p.name for p in D.glob('pilot-*-errors.bin')]
left=F(1,10**23)-q
r={'passed':True,'campaign_id':c['campaign_id'],'scope':c['scope'],'certificate_sha256':sha('certificate.json'),'joint_upper':c['joint_upper'],'target_logical':c['target_logical'],'logical_capacity':c['logical_capacity'],'physical_inner_slots':c['physical_inner_slots'],'inner_blocks':c['inner_blocks'],'outer_unpriced_encoding_check_count':c['unpriced_outer_encoding_checks'],'inner_location_counts_per_basis':c['inner_location_counts_per_basis'],'native_pilot':pilots,'native_outer':decodes,'native_full_10m_run':False,'actual_active_ftqc_target_certified':False,'remaining_outer_fault_budget_per_both_basis_union':{'numerator':left.numerator,'denominator':left.denominator},'tests':5,'refined':{'certificate_sha256':sha('refined-certificate.json'),'joint_upper':ref['joint_upper'],'physical_inner_slots':ref['physical_inner_slots'],'logical_capacity':ref['logical_capacity'],'inner_blocks':ref['inner_blocks'],'outer_unpriced_encoding_check_count':ref['unpriced_outer_encoding_checks'],'proof':ref['proof'],'selected_single_counts':ref['selected_single_counts']},'files':{x:sha(x)for x in sorted(files)},'resource_notes':'Simultaneous inner slots only; no physical outer encode/syndrome circuit, routing, feedforward, recovery, coherent live logical state, or extra operational hardware allocated. Full 10M joint bound is conditional on ideal outer preparation and disjoint independent actual-model inner basis error channels; pilot demonstrates only terminal residual processing. A product known-basis-state experiment is not coherent quantum memory. Cannot reserve any positive outer fault contribution without externally justified bound; one unprotected p=.001 operation alone exceeds remaining budget.'}
(D/'receipt.json').write_text(json.dumps(r,sort_keys=True,separators=(',',':')));print(sha('receipt.json'))
