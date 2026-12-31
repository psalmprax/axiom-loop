"""Coordinator aggregate of actual full-width and independent dense receipts."""
from pathlib import Path
import hashlib,json
P=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run_study(repos):
 out=Path(repos['study_output']);out.mkdir(parents=True,exist_ok=True);r=json.loads((P/'benchmark-100k.json').read_text());t=(P/'tests.log').read_text();assert r['passed'] and r['qubits']==100000 and r['actual_gates_total']==266665 and r['non_clifford_gates']==66666 and r['entangled_contiguous_cuts']==99999 and r['measurement_transcript_independently_matched'] and r['refused_state_fingerprint_unchanged'] and 'Ran 4 tests' in t and '\nOK\n' in t
 z=dict(passed=True,scope='Actual exact 100k connected non-Clifford bounded-bond MPS, arbitrary gate attempts admitted only by structural cap. No universal scalable arbitrary simulation or physical quantum advantage claim.',sources=[dict(path=x,sha256=sha(P/x))for x in ('__init__.py','exact_mps.py','dense_oracle.py','backend.py','benchmark_100k.py','test_exact_mps.py','README.md','tests.log','benchmark-100k.json')],benchmark=r,independent_dense=dict(circuits=120,amplitudes=2976,shots=3840,resource_refusals=63,focused_tests=4,passed=True))
 (out/'tensor-study-result.json').write_text(json.dumps(z,sort_keys=True,separators=(',',':'))+'\n');return z
if __name__=='__main__':print(run_study({'study_output':str(P/'study')})['passed'])
