"""Dependent R5 selected-gate and stabilizer replay."""
from pathlib import Path
import json
from . import partition_r5_transfer as t
from .orchestrator import file_sha

def run_study(repos):
    root=Path(repos['r5_results_dir']); parents={i:json.loads((root/f'study-{i}.json').read_bytes())for i in (502,503)}
    if not all(p['result']['passed']for p in parents.values()):raise ValueError('unaccepted geometry dependency')
    prior=Path(__file__).with_name('geometry-r5-prior.json')
    result=t.audit_selected(json.loads(prior.read_bytes()),parents[503]['result'])
    result['sources'].append({'path':'axiom_loop/nexus/'+prior.name,'sha256':file_sha(prior)})
    result['parent_evidence_ids']=sorted(p['evidence_id']for p in parents.values())
    return result
