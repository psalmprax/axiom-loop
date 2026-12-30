"""Replay all serialized actual inputs with hardened verifier and specialized oracles."""
from run_cases import *
from pathlib import Path
import json,time,hashlib
R=Path(__file__).parent
def main():
    rows=json.loads((R/'cases.json').read_text());m=json.loads((R/'summary.json').read_text());assert hashlib.sha256((R/'cases.json').read_bytes()).hexdigest()==m['cases_sha256'];assert [r['id']for r in rows]==list(range(64000,82000));assert len({digest(r['input']['spec'])for r in rows})==18000
    t=time.time();counts=Counter();examples=[]
    for r in rows:
        id=r['id'];k=r['domain'];i=(id-64000)%3000;kind=0 if i<1000 else 1 if i<1500 else 2 if i<2000 else 3 if i<2500 else 4
        j=i-(0,1000,1500,2000,2500)[kind];x=r['input'];s=x['spec'];extra=None
        if kind==1:extra=(x['order'],r['family'].split('_',1)[1])
        elif kind==4:extra=(x['rejected_order'],x['admitted_order'])
        q=run_case(id,k,kind,j,s,extra,examples);q['domain']=k
        assert q==r,(id,r.get('family'),q.get('status'))
        counts[q['status']]+=1
        if id%1000==999:print(id,dict(counts),round(time.time()-t,2),flush=True)
    old=json.loads((R/'example-certificates.json').read_text());assert examples==old
    # Extra schema/resource/normalization tampering controls, not numbered cases.
    s={'semiring':'counting','variables':{'x':4},'factors':[],'keep':[]};c=certify(s)
    assert c['output']['values']==[4] # absent variable sum of four identities
    assert not verify_certificate(s,c,2)
    for field in ('order','operations','raw_final_table','schema','local_cap'):
        bad=deepcopy(c);bad.pop(field);assert not verify_certificate(s,bad)
    bad=deepcopy(c);bad['extra']='bad';assert not verify_certificate(s,bad)
    bad=deepcopy(c);bad['steps'][0]['table']['values']=[True];assert not verify_certificate(s,bad)
    bad=deepcopy(c);bad['peak_local_assignments']=True;assert not verify_certificate(s,bad)
    too_big={'semiring':'counting','variables':{},'factors':[{'scope':[],'values':[2**4097]}],'keep':[]}
    try:certify(too_big)
    except Refused:pass
    else:raise AssertionError
    s2={'semiring':'probability','variables':{'x':2},'factors':[{'scope':['x'],'values':[0,0]}],'keep':['x'],'normalize':True}
    try:certify(s2)
    except Refused:pass
    else:raise AssertionError
    # Fail-closed global oracle bound even with a trivial factor graph.
    huge={'semiring':'boolean','variables':{f'x{i:03}':2 for i in range(120)},'factors':[],'keep':[]}
    c=certify(huge);assert c['peak_local_assignments']==2 and c['output']['values']==[True]
    try:direct_oracle(huge)
    except Refused:pass
    else:raise AssertionError
    out={'all_serialized_cases_replayed':len(rows),'all_records_exact':True,'all_example_certificates_exact':len(examples),'statuses':dict(counts),'all_semantic_input_digests_unique':True,'extra_schema_and_resource_controls':'pass','isolated_120_axes_global_assignments':2**120,'isolated_120_axes_peak_local_assignments':c['peak_local_assignments'],'seconds':time.time()-t}
    (R/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
if __name__=='__main__':main()
