"""Compose newly verified GTC candidates over exact original frozen offsets."""
import argparse,collections,hashlib,json
from adapter import P,ROOT,COMMIT,digest,load,require,validate,metric
from compose import compose,CAMPAIGN,BASELINE_RECEIPT_IDS,sha
def upgraded(primary,heldout,program,r4,campaign,baseline_receipts,*,trusted_upgrade_receipt_ids):
    old=compose(*baseline_receipts,program,r4,campaign)
    up=(primary,heldout)
    require({digest(r)for r in up}==set(trusted_upgrade_receipt_ids),'external upgrade receipt pin mismatch')
    by={r['source_sha256']:r for r in up}
    require(set(by)==set(old['candidate_hashes']),'upgrade parent identity mismatch')
    for r in up:
        require(r['passed']is True and r['apedp_commit']==COMMIT and r['width']==100000 and r['wire_coverage']==100000 and r['verified_source_gate_coverage']==r['source_metric']['gates'] and r['verified_candidate_gate_coverage']==r['candidate_metric']['gates'] and len(r['rows'])==r['support_components'],'invalid upgrade scoped proof')
        require(r['candidate_metric']['gates']<=r['source_metric']['gates']and r['candidate_metric']['toffoli_like']<=r['source_metric']['toffoli_like'],'resource regression')
    new=collections.Counter();tiles=[];pos=0;regions=0
    for i,t in enumerate(program['tiles']):
        r=by[t['template_sha256']];require(t['offset']==pos and t['width']==100000,'invalid offset')
        new.update(r['candidate_metric']);regions+=r['support_components'];pos+=t['width'];tiles.append(dict(t,template_sha256=r['candidate_sha256']))
    require(pos==10000000 and len(tiles)==100 and new['gates']<old['candidate_metric']['gates'] and new['toffoli_like']<=old['candidate_metric']['toffoli_like'],'nonimproving upgrade')
    return dict(passed=True,schema='qos.nexus.apedp.composition-upgrade.v1',problem_id=CAMPAIGN,apedp_commit=COMMIT,source_layout_sha256=old['layout_sha256'],candidate_layout_sha256=digest(tiles),parent_candidate_hashes=old['candidate_hashes'],candidate_hashes=sorted(r['candidate_sha256']for r in up),physical_positions_covered=pos,composed_regions=regions,actual_offset_tiles=100,distinct_verified_templates=2,r4_metric=old['candidate_metric'],candidate_metric=dict(new),gate_savings=old['candidate_metric']['gates']-new['gates'],ccx_savings=old['candidate_metric']['toffoli_like']-new['toffoli_like'],upgrade_template_receipt_ids=sorted(trusted_upgrade_receipt_ids),original_to_r4_template_receipt_ids=old['template_receipt_ids'],scope='transitive original→R4→GTC exact arbitrary dirty values and phase; two APEDP-verified local templates, tensor product at all 100 offsets; no generic hardware claim')
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--trusted-receipt-id',action='append',required=True);a=parser.parse_args()
    require(len(a.trusted_receipt_id)==2,'two trusted APEDP receipts required')
    c=P.parent/'campaign.json';p=ROOT/'qos-r3/program/results/stable10m/program.json';r=ROOT/'qos-r4/engine/results/10m-integrated.json'
    campaign=load(c);require(sha(r)==campaign['problem']['inputs']['workloads']['arith']['artifact_sha256'],'R4 artifact pin mismatch')
    pr,he=load(P/'primary-nexus.json'),load(P/'heldout-nexus.json')
    # Bind independent certificate to the actual exact candidate bytes, not
    # merely a producer's declared digest; compare resource counts again.
    for tag,row in [('primary',pr),('heldout',he)]:
        path=P.parent/'gtc/output'/f'{tag}-nexus-candidate.json.gz';artifact=validate(load(path))
        require(digest(artifact)==row['candidate_sha256'] and metric(artifact)==row['candidate_metric'],'candidate artifact mismatch')
    out=upgraded(pr,he,load(p),load(r),campaign,[load(P/'primary.json'),load(P/'heldout.json')],trusted_upgrade_receipt_ids=a.trusted_receipt_id)
    out.update(artifact_pins={'campaign':sha(c),'r4_parent':sha(r),'r3_program':sha(p),'primary_upgrade_receipt':sha(P/'primary-nexus.json'),'heldout_upgrade_receipt':sha(P/'heldout-nexus.json')})
    (P/'composed10m-nexus.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()
