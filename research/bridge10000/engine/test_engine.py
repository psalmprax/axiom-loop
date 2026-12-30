"""Replay saved actual inputs, basis charts, identity/zero and compatibility proof controls."""
from ordered_bridge import *
from pathlib import Path
from copy import deepcopy
import json,time
R=Path(__file__).parent
def main():
    rows=json.loads((R/'cases.json').read_text());summary=json.loads((R/'summary.json').read_text());assert hashlib.sha256((R/'cases.json').read_bytes()).hexdigest()==summary['cases_sha256'];assert [r['id']for r in rows]==list(range(6400,8200));assert len({digest(r['input']['spec'])for r in rows})==1800
    started=time.time();counts=Counter();basis=[];compatibility_control=False
    for r in rows:
        s=r['input']['spec'];family=r['family']
        if r['status']=='pass':
            c=r['certificate'];assert verify(s,c) and c['output']==oracle(s)
            bad=deepcopy(c);bad['trace'].append({'corruption':True});assert not verify(s,bad)
            # A nonorthogonal invertible rational shear, with exact inverse, on 60 positives.
            if (r['id']-6400)%15==0:
                n=s['dimension'];P=[[int(i==j) for j in range(n)]for i in range(n)];P[0][1]='3/2'
                q=basis_transport(s,P);assert q['exact_operator_similarity'];basis.append({'id':r['id'],'field':s['field'],'source_output_digest':digest(q['source']['output']),'target_output_digest':digest(q['target']['output']),'basis':q['basis'],'inverse_basis':q['inverse_basis']})
            if family=='compatible_commuting_gather'and not compatibility_control:
                G=parse(s);A=Algebra(G.field,G.dimension);f,g=G.factors[1:]
                # Prove at least one incompatible pair does not commute even though compatible assignments all do.
                for x in f.values:
                    for y in g.values:
                        if A.mul(x,y)!=A.mul(y,x):
                            assert c['trace'][0]['mode']=='commuting_gather';compatibility_control=True;break
                    if compatibility_control:break
            counts['pass']+=1
        elif r['status']=='counterexample':
            assert verify(s,r['certificate']);a=oracle(s);bad=deepcopy(s);bad['factors']=[s['factors'][i]for i in r['input']['wrong_factor_order']];assert oracle(bad)==r['naive_regrouped_output']!=a==r['exact_output'];counts['counterexample']+=1
        elif family=='unsafe_commute_refusal':
            try:certify(s,strategy='commute')
            except Refused as e:assert e.witness==r['witness'] and e.witness['AB']!=e.witness['BA']
            else:raise AssertionError
            assert verify(s,r['fallback_certificate']);counts['refused']+=1
        elif family=='malformed_refusal':
            for fn in (evaluate,oracle,certify,optimize):
                try:fn(s)
                except Refused:pass
                else:raise AssertionError
            counts['refused']+=1
        else:raise AssertionError(r['id'])
    assert dict(counts)==summary['statuses'] and len(basis)==60 and compatibility_control
    # True empty ordered product, hidden independent axis multiplicity, zero annihilator.
    s={'field':'Q','dimension':2,'variables':{'x':3},'factors':[],'keep':[]}
    assert certify(s)['output']['values']==[[['3','0'],['0','3']]]
    s0={'field':'Q','dimension':2,'variables':{'x':2},'factors':[{'scope':[],'values':[[[0,0],[0,0]]]}],'keep':[]}
    assert certify(s0)['output']['values']==[[['0','0'],['0','0']]]
    try:basis_transport(s,[[1,2],[2,4]])
    except Refused:pass
    else:raise AssertionError('singular chart admitted')
    out={'all_serialized_cases_replayed':len(rows),'statuses':dict(counts),'all_semantic_input_digests_unique':True,'exact_common_basis_similarity_cases':len(basis),'basis_cases':basis,'incompatible_cross_table_pair_noncommutes_but_compatible_pair_proof_passed':compatibility_control,'identity_zero_isolated_axis_and_singular_chart_checks':'pass','seconds':time.time()-started}
    (R/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='basis_cases'},flush=True)
if __name__=='__main__':main()
