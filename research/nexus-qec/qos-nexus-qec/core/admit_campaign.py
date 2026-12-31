"""Bind replayed specialist results to the fenced NEXUS ledger, with exact scoped admissions."""
from campaign import D,c,Ledger,sha
from policy import decision,SAME,FIXED,IDEAL,CIRCUIT,FINITE,baseline
from fractions import Fraction
import json

def load(p): return json.loads((D/p).read_text())
def evidence(*paths): return {str(p):sha(D/p) for p in paths}
def checked(p):
    v=load(p)
    if v.get('passed') is not True: raise ValueError(f'not independently verified: {p}')
    return v

def main():
    claim=load('results/claims.json'); pid=claim['problem_id']; parent=claim['baseline_evidence_id']; admissions=[]
    def candidate(scope,width,physical,error,proof,same,label,path):
        x=dict(scope=scope,width=width,physical=physical,joint_upper=str(Fraction(error)) if error is not None else None,proof_verified=proof,same_contract=same,label=label,evidence_sha256=sha(D/path))
        out={'candidate':x,'admission':decision(x)};admissions.append(out);return out
    bound=checked('bound/unique-combined-receipt.json'); independent=checked('audit/sequence-independent.json'); assert bound['campaign_id']==pid==independent['problem_id'] and independent['producer_receipt_sha256']==sha(D/'bound/unique-combined-receipt.json')
    for distance,width in ((11,100000),(13,10000000)):
        match=[r for r in independent['rows'] if r['distance']==distance]; rows=[r for r in bound['rows'] if r['distance']==distance]
        if len(match)!=2: continue
        for row in rows: assert Fraction(row['upper'])==Fraction(next(r['upper'] for r in match if r['basis']==row['basis']))
        joint=sum(Fraction(r['upper']) for r in rows)*width; assert joint==Fraction(rows[-1]['joint_'+str(width)])
        candidate(SAME,width,width*rows[-1]['physical_per_logical'],joint,True,True,f'd{distance} unique geodesic bound','bound/unique-combined-receipt.json')
    assert any(a['candidate']['width']==10000000 and a['admission']['decision']=='promoted_scoped_memory' for a in admissions)
    geo=checked('audit/geometry-independent.json'); assert geo['problem_id']==pid and geo['geometry_matrix_raw_sha256']==sha(D/'geometry/matrices.json')
    for row in geo['recursive_alternatives']:
        candidate(IDEAL if row['mode']=='data_only' else FIXED,10000000,row['total'],row['claimed_joint_upper'],True,False,row['mode'],'audit/geometry-independent.json')
    bch=checked('audit/bch-independent.json');assert bch['problem_id']==pid
    for row in bch['rows']: assert row['raw_sha256']==sha(D/'rate-bound/output'/row['file'])
    rate=checked('rate-bound/output/rate-bound-receipt.json');assert rate['problem_id']==pid
    # The producer's interval proof is reviewed by the separate rate audit below.
    rate_audit=checked('audit/rate-independent.json');assert rate_audit['producer_receipt_sha256']==sha(D/'rate-bound/output/rate-bound-receipt.json')
    for row in rate_audit['admission_rows']:
        candidate(FIXED,10000000,row['physical'],row['joint_upper'],True,False,row['label'],'audit/rate-independent.json')
    disc=checked('discovery/receipt.json');da=checked('discovery/independent.json');assert disc['problem_id']==pid and da['receipt_sha256']==sha(D/'discovery/receipt.json')
    ca=checked('audit/circuit-independent.json');assert ca['problem_id']==pid
    cx=checked('circuit/order2-x.json');cz=checked('circuit/order2-z.json')
    assert cx['gtc_vs_integer_table_disagreements']==cz['gtc_vs_integer_table_disagreements']==0
    role_paths={
      'bound':['bound/unique-combined-receipt.json','bound/mag-receipt.json','audit/sequence-independent.json'],
      'geometry':['geometry/search.json','geometry/search-14.json','geometry/matrices.json','geometry/accounting-gauged.json','geometry/replay-gauged.json','audit/geometry-independent.json'],
      'rate-bound':['rate-bound/output/rate-bound-receipt.json','audit/bch-independent.json','audit/rate-independent.json','rate-bound/output/mixed-10m-x.json','rate-bound/output/mixed-10m-z.json'],
      'discovery':['discovery/receipt.json','discovery/independent.json'],
      'circuit':['circuit/order2-x.json','circuit/order2-z.json','circuit/confirm-x.json','circuit/confirm-z.json','circuit/higher-single.json','audit/circuit-independent.json'],
      'audit':['audit/r3-bound-independent.json','audit/sequence-independent.json','audit/geometry-independent.json','audit/bch-independent.json','audit/rate-independent.json','audit/circuit-independent.json']}
    scope={'bound':'exact unchanged model','geometry':'ideal final recovery only','rate-bound':'fixed duration destructive endpoint','discovery':'d3 phenomenological','circuit':'finite simulated circuit panels','audit':'independent source/semantic replay'}
    ids={}
    with Ledger(D/'results/campaign.sqlite') as l:
        def finish(role,payload,parents):
            q=claim['claims'][role];r=l.get_unit(q['unit_id'])
            if r['state']=='done':
                eid=r['result_evidence'];old=json.loads(l.db.execute('select body from evidence where evidence_id=?',(eid,)).fetchone()[0]);assert old['payload']==payload;return eid
            l.charge(q['unit_id'],role,q['fence'],'record-specialist-receipt',1)
            return l.finish(q['unit_id'],role,q['fence'],payload,sources=parents)
        for role,paths in role_paths.items():
            ids[role]=finish(role,{'problem_id':pid,'scope':scope[role],'artifacts':evidence(*paths)},[parent]+(list(ids.values()) if role=='audit' else []))
        for role in ['bound','geometry','rate-bound','discovery','circuit']:
            l.verify_evidence(ids[role],'audit','pass',{'scope':scope[role],'artifacts':evidence(*[p for p in role_paths[role] if p.startswith('audit/') or p.endswith('independent.json')]),'note':'review covers listed independent receipt scope only; not full hardware proof'})
        ids['loop']=finish('loop',{'problem_id':pid,'admissions':admissions,'actual_specialists':6,'analytical_fault_subsets_per_basis':2**58,'enumerated_fault_subsets_per_basis':456838,'scope':'case coverage by theorem plus subset enumeration; not agent count'},[parent,*ids.values()])
        tip=l.tip(); audit=l.audit(anchor=tip); assert all(l.get_unit(i)['state']=='done' for i in range(7))
        receipt={'passed':True,'problem_id':pid,'admissions':admissions,'role_evidence':ids,'ledger_tip':tip,'ledger_audit':audit,'actual_specialists':6,'analytical_fault_subsets_per_basis':2**58,'sampled_subsets_per_basis':456838,'scope':'same-model promotion only; alternatives separately classified'}
    (D/'results/admission.json').write_bytes(c.canonical_bytes(receipt));return receipt
if __name__=='__main__':print(json.dumps(main(),indent=2))
