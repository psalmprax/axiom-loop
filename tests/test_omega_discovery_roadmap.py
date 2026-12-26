import copy
import pytest
from axiom_loop.research.omega_roadmap_controller import policy_replay,seal_receipts,verify_chain

def record(h,g,a,b):return {'content':h,'group':g,'costs':{'a':a,'b':b}}

def test_policy_equal_budget_holdout_and_leakage():
    train=[record('1','x',1,5),record('2','x',1,5),record('3','y',9,1),record('4','y',9,1)]
    test=[record('5','x',1,5),record('6','y',9,1)]
    r=policy_replay(train,test)
    assert r['context_total']==2 and r['fixed_total']==6 and not r['promotion']
    with pytest.raises(ValueError):policy_replay(train,train)
    with pytest.raises(ValueError):policy_replay(train, [record('5','x',float('nan'),5)])
    with pytest.raises(ValueError):policy_replay(train, test,0)

def test_receipt_mutation_and_external_anchor():
    r={'id':'D01','scope':'exact','evidence':{'count':1},'promotion':False}
    ledger=seal_receipts([r]);assert verify_chain(ledger,expected_tail=ledger['tail'])
    changed=copy.deepcopy(ledger);changed['records'][0]['evidence']['count']=2
    with pytest.raises(ValueError):verify_chain(changed)
    r['evidence']['count']=2;resealed=seal_receipts([r])
    with pytest.raises(ValueError):verify_chain(resealed,expected_tail=ledger['tail'])
    r['promotion']=True
    with pytest.raises(ValueError):seal_receipts([r])

def test_cross_repo_exact_program_and_tensor():
    from scientia_x.omega_discovery_roadmap import discover,synthesize
    from apedp_dyn.omega_discovery_roadmap_certificate import verify_program
    from axiom_gtc.omega_tensor_roadmap import refine
    from apedp_dyn.omega_field_isotopy_certificate import verify_terms
    from itertools import product
    p=list(product(range(3),repeat=2));r=discover(p,[x*y+x for x,y in p],degree=2,max_terms=2)
    poly=r['candidates'][0];verify_program(poly,synthesize(poly)['tree'],2)
    terms=[(1,3,7),(1,2,6)];t=[[0]*3 for _ in range(3)]
    for i,j in product(range(3),repeat=2):
        for a,b,c in terms:
            if a>>i&1 and b>>j&1:t[i][j]^=c
    verify_terms(t,refine(3,terms)['terms'])

def test_bounded_training_revision_only():
    from axiom_loop.research.omega_roadmap_controller import bounded_policy_revision
    train=[record('1','x',1,5),record('2','x',1,5)]
    # Evaluation would prefer B; it cannot change the choice.
    test=[record('3','x',10,1)]
    r=bounded_policy_revision(train,test,['b'],'a')
    assert r['selected']=='a' and r['evaluation_selected']==10 and not r['promotion']
    with pytest.raises(ValueError):bounded_policy_revision(train,test,['b','b'],'a')
