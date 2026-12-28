import json
from importlib.util import find_spec
import pytest

if any(find_spec(x) is None for x in ('apedp_dyn','axiom_gtc','scientia_x')):
    pytest.skip('quantum companion repositories required',allow_module_level=True)
from axiom_loop.quantum.controller import run
from axiom_loop.quantum.fixtures import fixture
from axiom_loop.quantum.model import digest


def semantic(result):
    return [{k:v for k,v in e.items() if k not in ('prior','hash','wall_seconds','cpu_seconds')} for e in result['events']]


def test_replayed_search_feedback_rejects_rehashed_corruption(tmp_path):
    p=tmp_path/'search.json';ref=fixture('phase_scratch',123)
    params={'policy':'full_egd','budget':6,'seed':17}
    part=run(ref,checkpoint=p,stop_after=3,**params);raw=p.read_bytes()
    assert part['attempts']==3 and not part['complete']
    for key,value in [('gain',999),('exact',False),('prediction',{'answer':9}),('verification_gate_evaluations',0)]:
        x=json.loads(raw);x['events'][0][key]=value
        prior='0'*64
        for e in x['events']:
            e['prior']=prior;e.pop('hash');e['hash']=digest(e);prior=e['hash']
        p.write_text(json.dumps(x))
        with pytest.raises(ValueError,match='semantic replay'):run(ref,checkpoint=p,**params)
    p.write_bytes(raw)
    resumed=run(ref,checkpoint=p,**params);full=run(ref,**params)
    assert resumed['best_id']==full['best_id'] and digest(semantic(resumed))==digest(semantic(full))
    assert resumed['attempts']==full['attempts']==6


def test_empty_search_checkpoint_is_resumable(tmp_path):
    p=tmp_path/'empty.json';ref=fixture('scratch_fanout',42)
    a=run(ref,checkpoint=p,stop_after=0,budget=2)
    assert p.is_file() and a['attempts']==0
    b=run(ref,checkpoint=p,budget=2)
    assert b['complete'] and b['attempts']==2
