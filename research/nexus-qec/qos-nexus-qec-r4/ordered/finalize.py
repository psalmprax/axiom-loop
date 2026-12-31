import json,hashlib
from pathlib import Path
from fractions import Fraction
D=Path(__file__).parent
def get(x):return json.load(open(D/x))
def h(x):return hashlib.sha256((D/x).read_bytes()).hexdigest()
c=get('certificate.json');x=get('native-x.json');z=get('native-z.json');a=get('native-adverse-x.json');t=get('native-tests.json');p=get('homogeneous-proof.json');r=get('screen.json');b=get('screen-broad.json')
q=Fraction(c['joint_upper']['numerator'],c['joint_upper']['denominator'])
assert q<=Fraction(1,10**23) and p['homogeneous_no_go']
for y in [x,z]:
 assert y['target_errors']==y['padding_errors']==0 and y['target_read']==10_000_000 and y['data_samples']==c['data']
assert a['target_errors']>0 and t['actual_correctable_cases']==8500
files=['screen.py','screen.json','screen-broad.json','screen_broad.py','prove_hom.py','homogeneous-proof.json','certify.py','certificate.json','decode.cpp','manifest.txt','native-x.json','native-z.json','native-tests.json','native-adverse-x.json']
files+=[y.name for y in D.glob('n*-matrix.json')]+[y.name for y in D.glob('n*-decoder.txt')]
rec={'passed':True,'scope':'pure primitive BCH m=3..11, two independent concatenated endpoint blocks, disjoint axis experiments; bounded deterministic decoder plus independent data noise, no active gate-level FTQC claim. Exact selected tail; exact homogeneous cost-cap obstruction only; heterogeneous selection numerical, not global optimality.','logical_target':10_000_000,'logical_capacity':c['allocated_logical'],'data_samples_per_basis':c['data'],'modeled_checks':c['ancillas'],'modeled_physical':c['physical'],'joint_upper':c['joint_upper'],'target_upper':{'numerator':1,'denominator':10**23},'component_codes':[[y['tag']for y in x['components']]for x in c['tiles']],'native_replays':[x,z,a],'native_tests':t,'homogeneous_no_go':p,'catalog_screen_counts':{'catalog':len(r['catalog']),'ratio_pruned_profile_count':r['profiles'],'single_tile_cap_profile_count':b['profiles'],'single_tile_cap_profile_depths':b['depth_counts']},'sources':{x:h(x)for x in sorted(files)},'parent_r3_receipt_sha256':hashlib.sha256((D.parent.parent/'qos-nexus-qec-r3/block/receipt.json').read_bytes()).hexdigest()}
(D/'receipt.json').write_text(json.dumps(rec,sort_keys=True,separators=(',',':')))
print(h('receipt.json'))
