from pathlib import Path
import json,hashlib
from statistics import mean
r=Path(__file__).parent
def load(path):return json.loads((r/path).read_text())
def receipt(name,model,salts):
    binary=r/f'{name}-{model}.kmb';h=hashlib.sha256(binary.read_bytes()).hexdigest()
    a=[load(f'{name}-{model}-{s}.json') for s in salts]
    for v in a:
        assert v['status']=='PASS' and v['verified_shots']==102400 and v['phase_errors']==v['value_errors']==0 and v['circuit_sha256']==h,(name,model,v)
    return dict(model=model,sha256=h,qubits=a[0]['num_qubits'],toffoli=[v['toffoli_count'] for v in a],scores=[v['score'] for v in a],
        mean_score=mean(v['score'] for v in a),salts=salts,shots=sum(v['verified_shots'] for v in a))
rows={}
for name in ('gf4-n2','gf8-n2','gf8-n4','gf16-n2','gf32-n2','gf8-n6','gf16-n4'):
    base='lookup' if name not in ('gf8-n6','gf16-n4') else 'support-chain'
    bsalts=['r23-proof-a','r23-proof-b'] if base=='lookup' else ['r23-heldout-a','r23-heldout-b']
    prev=receipt(name,base,bsalts)
    model='affine' if name=='gf4-n2' else 'support-pivot'
    salt=['r23-proof-a','r23-proof-b'] if model=='affine' else ['r23-pivot-a','r23-pivot-b']
    new=receipt(name,model,salt)
    proof=load(f'{name}.json')['proof'] if model=='affine' else load(f'{name}-support-pivot.json')[0]['proof']
    assert proof['status'].startswith('EXACT') and proof['qubits']==new['qubits']
    assert max(new['scores'])<min(prev['scores'])
    rows[name]=dict(baseline=prev,candidate=new,improvement_pct=100*(1-new['mean_score']/prev['mean_score']),proof=proof)
state=load('state-decomposition.json')
out=dict(round='R23',status='SCALED_IMPROVEMENTS_NO_FULL_COMPETITION_PROMOTION',leaderboard_user_reported=33.94667,
    full_size_candidate=False,rows=rows,verified_candidate_shots=sum(v['candidate']['shots'] for v in rows.values()),
    state_cases=sum(x['summary']['cases'] for x in state.values()),state_results={k:v['summary'] for k,v in state.items()},
    conjectures=load('theorems.json'),new_unit_tests=14,
    qualification='Exact finite-domain proof and local official verifier; scope is scaled DQI, not full benchmark. State results are numerical checks with proofs for specified constructive cases.')
(r/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
for k,v in rows.items():print(k,v['baseline']['qubits'],v['candidate']['qubits'],v['baseline']['mean_score'],v['candidate']['mean_score'],v['improvement_pct'])
print('shots',out['verified_candidate_shots'],'state cases',out['state_cases'])
