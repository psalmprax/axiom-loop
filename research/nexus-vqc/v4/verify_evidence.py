"""Recompute exact structured outputs and frozen selection ledgers.
Wall-clock measurements and device availability are observational, not
portable correctness criteria. Independent simulator shots are rerun separately.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from benchmark import workloads,stream_trial
from portfolio import make,independent,COUNT
from axiom_loop.vqc.hybrid_integration import verify_boolean_execution,repetition_trial
HERE=Path(__file__).parent

def verify_streams():
    data=json.loads((HERE/'evidence'/'benchmark.json').read_text())
    rows=list(workloads())
    assert len(rows)==len(data['ten_million'])
    for item,(name,n,g,b) in zip(data['ten_million'],rows):
        actual=stream_trial(name,n,g,b,250000)
        for k in ('name','width','copies','logical_slots','output_sha256','materialized_output_bytes','correlation_errors','ones','uniform_rank','biased_factors'):
            assert actual[k]==item[k],(name,k,actual[k],item[k])
        print(name,'exact stream digest verified',flush=True)
    name,n,g,b=rows[0];actual=stream_trial(name,n,g,b,25_000_000)
    item=data['billion']
    for k in ('logical_slots','output_sha256','materialized_output_bytes','correlation_errors','ones'):
        assert actual[k]==item[k],(k,actual[k],item[k])
    assert actual['logical_slots']==1_000_000_000
    print('1B exact stream digest verified',flush=True)

def verify_portfolios():
    for path in sorted((HERE/'evidence').glob('portfolio*.json')):
        data=json.loads(path.read_text());total={k:0 for k in data['totals']}
        for ep in data['episodes']:
            c=make(ep['alphabet'])
            for arm,v in ep['arms'].items():
                assert v['completed_batches']*COUNT==v['completed_verified_words']
                rng=np.random.default_rng(ep['seed']);h=hashlib.sha256()
                for _ in range(v['completed_batches']):
                    words=independent(c,rng.bit_generator.random_raw(COUNT));h.update(words.tobytes())
                assert h.hexdigest()==v['checked_sha256'],(path.name,ep['episode'],arm)
                if v['training_medians_ns']:assert v['method']==min(v['training_medians_ns'],key=v['training_medians_ns'].get)
                total[arm]+=v['completed_verified_words']
        assert total==data['totals']
        fixed=max((a for a in total if a!='adaptive'),key=total.get)
        assert fixed==data['best_fixed']
        wins=sum(e['arms']['adaptive']['completed_verified_words']>e['arms'][fixed]['completed_verified_words'] for e in data['episodes'])
        assert wins==data['paired_wins']
        assert (total['adaptive']>=1.05*total[fixed] and wins>=9)==data['promotion_gate']
        print(path.name,'complete output hashes and promotion gate verified',flush=True)

def verify_prefix():
    data=json.loads((HERE/'evidence'/'prefix.json').read_text())
    for item in data:
        k=item['alphabet'];c=make(k)
        tape=np.random.default_rng(20270101+k).bit_generator.random_raw(item['words'])
        expected=independent(c,tape)
        actual=c.decode_tape(tape,np.random.default_rng(42))
        assert np.array_equal(expected,actual)
        assert hashlib.sha256(actual.tobytes()).hexdigest()==item['same_tape_sha256']
    print('prefix classifier exact output digests verified',flush=True)

def verify_integration():
    data=json.loads((HERE/'evidence'/'integration.json').read_text())
    assert verify_boolean_execution(data['compiler']['receipt'])==data['compiler']['replay']
    actual=repetition_trial()
    for k in ('raw_errors','decoded_errors','exact_model_risk','verified_syndrome_states'):
        assert actual[k]==data['virtual_repetition'][k]
    for r in data['r14_projected']:
        path=HERE.parents[1]/'nexus-qec'/'r14'/'binaries'/f"robust-0-{r['basis']}.qpy.xz"
        assert hashlib.sha256(path.read_bytes()).hexdigest()==r['physical_circuit_sha256']
        assert r['max_signed_discrepancy']<=r['model_mass_enclosure']+1e-10
    print('QDC certificate, virtual QEC outcomes and R14 binary binding verified',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--skip-portfolio',action='store_true');a=p.parse_args()
    verify_streams();verify_prefix();verify_integration()
    if not a.skip_portfolio:verify_portfolios()
