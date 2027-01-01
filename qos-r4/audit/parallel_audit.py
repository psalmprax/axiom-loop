"""Fresh independent parallel merge adversarial panel, no shared edits."""
from pathlib import Path
import sys,copy,json,hashlib
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'parallel'))
import parallel_pass as p
from dense_process import equivalent,circuit
from panel import panels
def refuses(f):
    try:f()
    except (ValueError,TypeError,RuntimeError,AssertionError):return True
    return False
def run():
    pos,neg=panels();actual=0;bad_proposals=0;controls={};gate_saved=0
    # Positive cases include entangling prefixes and phase-sensitive suffixes:
    # independent process matrices check actual worker-selected merge, not
    # merely the expected fixture.
    for a,b,label in pos:
        r=p.run(a,workers=1)
        assert equivalent(a,r['circuit'])['equal'];assert r['receipt']['passed']
        assert len(r['circuit']['gates'])==len(b['gates'])
        actual+=1;gate_saved+=len(a['gates'])-len(r['circuit']['gates'])
    # Evaluate candidate optimizer against all adverse source circuits too.
    # It may find other legal simplifications, but not an invalid merge.
    for a,b,label in neg:
        r=p.run(a,workers=1);assert equivalent(a,r['circuit'])['equal'],label
        actual+=1;gate_saved+=len(a['gates'])-len(r['circuit']['gates'])
    # Two independent owner blocks with a barrier dividing later operations.
    a=circuit(4,[['CX',0,1],['CX',2,3],['CX',0,1],['CX',2,3],['H',1],['CX',0,1],['CX',0,1]])
    plan=p.partition(a);results=[p.local_candidate(j)for j in plan['jobs']]
    legit=p.verify_merge(a,plan,results);assert equivalent(a,legit['circuit'])['equal']
    assert len(legit['circuit']['gates'])==1 and legit['circuit']['gates'][0]==['H',1]
    def trial(name,mutate):
        q=copy.deepcopy(plan);r=copy.deepcopy(results);mutate(q,r);controls[name]=refuses(lambda:p.verify_merge(a,q,r));assert controls[name],name
    trial('missing_owner',lambda q,r:r.pop())
    trial('duplicate_owner',lambda q,r:r.__setitem__(1,copy.deepcopy(r[0])))
    trial('overlapping_plan_wire',lambda q,r:q['jobs'][1]['wires'].append(q['jobs'][0]['wires'][0]))
    trial('cross_owner_gate',lambda q,r:r[0].update(gates=[['CX',0,3]]))
    trial('same_owner_but_wrong_semantics',lambda q,r:r[0].update(gates=[['X',0]]))
    trial('opaque_worker_gate',lambda q,r:r[0].update(gates=[['Z',0]]))
    trial('forged_source_hash',lambda q,r:r[0].update(source_sha256='0'*64))
    trial('changed_barrier',lambda q,r:q['barriers'][0].update(gate=['Z',1]))
    trial('duplicate_index',lambda q,r:q['jobs'][1]['indices'].append(q['jobs'][0]['indices'][0]))
    trial('Boolean_worker_owner',lambda q,r:r[0].update(owner=False))
    # Root scope: disjoint semantic overlap across barriers remains legal,
    # but not within one segment. Stronger strict metadata validation note:
    q=copy.deepcopy(plan);q['jobs'][0]['owner']=False
    try:
        aliased=p.verify_merge(a,q,results)
        alias_accepted=True;assert equivalent(a,aliased['circuit'])['equal']
    except (ValueError,TypeError,RuntimeError,AssertionError):alias_accepted=False
    q=copy.deepcopy(results);q[0]['policy']='invented_metadata'
    try:
        fake=p.verify_merge(a,plan,q)
        fake_label=True;assert equivalent(a,fake['circuit'])['equal']
    except (ValueError,TypeError,RuntimeError,AssertionError):fake_label=False
    # Actual multiprocessing small control, same deterministic merge.
    serial=p.run(a,workers=1);multi=p.run(a,workers=3)
    assert serial['circuit']==multi['circuit'] and equivalent(a,multi['circuit'])['equal']
    out=dict(passed=True,actual_small_merges=actual+3,gate_savings=gate_saved,adversarial_refusals=controls,mixed_and_entangled_state_checks=True,parallel_worker_processes=multi['receipt']['actual_worker_processes'],deterministic_same_output=True,metadata_notes=dict(bool_owner_plan_alias_accepted=alias_accepted,arbitrary_policy_label_accepted=fake_label,scope='if accepted, no semantic mismatch; stricter untrusted metadata canonicalization advisable'),source_sha256=hashlib.sha256((P.parent/'parallel'/'parallel_pass.py').read_bytes()).hexdigest())
    (P/'parallel-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':run()
