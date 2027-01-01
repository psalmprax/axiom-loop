"""Campaign-bound exact APEDP disjoint offset composition and receipt."""
import argparse,hashlib,json
from pathlib import Path
from adapter import P,ROOT,COMMIT,digest,load,require
CAMPAIGN='dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
BASELINE_RECEIPT_IDS={'9f48358e9dadebba313ea13c096cd548e48a727ebddd408ed716d8fdbd8f27bb','c1e56ab8311c367b0c6ae668767f5319862a09e35eb19066de001a2ca5b47474'}
def compose(primary,heldout,program,r4,campaign,*,trusted_receipt_ids=BASELINE_RECEIPT_IDS):
    require({digest(primary),digest(heldout)}==set(trusted_receipt_ids),'externally pinned APEDP template receipt mismatch')
    require(digest(campaign['problem'])==campaign['problem_id']==CAMPAIGN,'campaign mismatch')
    bound=campaign['problem']['inputs']['workloads']['arith']
    require(campaign['problem']['inputs']['stage_pins']['science']==COMMIT,'campaign science pin')
    require(digest(program['layout'])==program['program_sha256']==r4['source_program_sha256'],'program layout digest')
    layout=program['layout'];require(layout['version']=='qos.disjoint-tiles.v1'and layout['qubits']==10000000 and layout['repeats']==50 and len(layout['pattern'])==2,'unsupported offset layout')
    by={r['candidate_sha256']:r for r in(primary,heldout)}
    require(set(r['source_sha256']for r in by.values())=={'be1d38270462448e48df89f5e9cadaeb959fbc3b1ec1f238c19fc0dafa586cc0','41783a7a83d94258ddd3267668ac60103811998ee342461d030d8b18ea9d6078'},'original source identity mismatch')
    require(set(by)==set(bound['templates'])==set(r4['candidate_hashes'])==set(layout['pattern']),'candidate/template identity mismatch')
    for r in by.values():
        require(r['passed']is True and r['apedp_commit']==COMMIT and r['width']==100000 and r['wire_coverage']==100000 and r['verified_source_gate_coverage']==r['source_metric']['gates'] and r['verified_candidate_gate_coverage']==r['candidate_metric']['gates'] and len(r['rows'])==r['support_components'],'invalid scoped APEDP result')
    tiles=program['tiles'];out=[];source=collections.Counter();candidate=collections.Counter();covered=0;local_regions=0
    for i,t in enumerate(tiles):
        require(type(t)is dict and set(t)=={'offset','template_sha256','width'} and type(t['offset'])is int and type(t['width'])is int and t['width']==100000 and t['offset']==covered and t['template_sha256']==layout['pattern'][i%2],'crossed, overlapping or incorrect tile placement')
        r=by[t['template_sha256']];covered+=t['width'];source.update(r['source_metric']);candidate.update(r['candidate_metric']);local_regions+=r['support_components'];out.append(t)
    require(covered==10000000 and len(tiles)==100 and digest(out)==bound['layout_sha256']==r4['layout_sha256'],'full offset coverage/digest mismatch')
    require(candidate['gates']==bound['gate_count']==r4['gates']and candidate['toffoli_like']==bound['toffoli_like']==r4['toffoli_like'],'campaign cost mismatch')
    return dict(passed=True,schema='qos.nexus.apedp.composition.v1',problem_id=CAMPAIGN,apedp_commit=COMMIT,layout_sha256=digest(out),r4_program_sha256=program['program_sha256'],candidate_hashes=sorted(by),source_hashes=sorted(r['source_sha256']for r in by.values()),distinct_100k_templates=2,physical_positions_covered=covered,actual_offset_tiles=100,composed_support_regions=local_regions,source_metric=dict(source),candidate_metric=dict(candidate),template_receipt_ids=sorted(digest(r)for r in by.values()),scope='exact tensor product of disjoint offset unitary maps, even entangled inputs; only 2 templates APEDP-executed, composition covers 100 offsets analytically; no 10M dense simulation or fresh physical samples')
import collections
def main():
    c=P.parent/'campaign.json';p=ROOT/'qos-r3/program/results/stable10m/program.json';r=ROOT/'qos-r4/engine/results/10m-integrated.json'
    campaign=load(c);require(sha(r)==campaign['problem']['inputs']['workloads']['arith']['artifact_sha256'],'exact R4 parent artifact mismatch')
    out=compose(load(P/'primary.json'),load(P/'heldout.json'),load(p),load(r),campaign)
    out.update(artifact_pins={'campaign':sha(c),'r4_parent':sha(r),'r3_program':sha(p),'primary_receipt':sha(P/'primary.json'),'heldout_receipt':sha(P/'heldout.json')})
    (P/'composed10m.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()
