"""Recheck producer exact certificate arithmetic without replaying long transfer."""
from pathlib import Path
from fractions import Fraction
import json
from model import ROOT,HERE,sha,req
def main():
 d=ROOT/'qos-nexus-qec-r5/certificate';prior=ROOT/'qos-nexus-qec-r4/circuit'
 camp=json.loads((HERE.parent/'campaign.json').read_text())
 req(sha(prior/'summary.json')==camp['problem']['inputs']['prior_circuit_summary_sha256'],'prior R4 summary')
 p=prior/'two-triangle-x31.json';r=json.loads(p.read_text());q=Fraction(r['per_memory_upper'])
 req(q==min(1,Fraction(r['finite_upper'])+Fraction(r['tail_upper']))and Fraction(r['one_basis_10M_union_upper'])==min(1,10_000_000*q),'prior arithmetic')
 rows=[]
 for dist in (13,31,41):
    upper=Fraction(0);source=[]
    for b in 'xz':
        f=d/f'optimized-{b}{dist}.json';a=json.loads(f.read_text());g=d/f'optimized-graph-{b}{dist}.json'
        req(a['campaign_id']==camp['problem_id']and a['new_graph_sha256']==sha(g),'certificate/graph pin')
        req(a['native_source_sha256']==sha(d/'block_transfer.cpp')and a['extraction_schedule_source_sha256']==sha(ROOT/'qos-nexus-qec-r5/extraction/schedule.py'),'source pins')
        x=Fraction(a['per_memory_upper']);req(x==min(1,Fraction(a['finite_upper'])+Fraction(a['tail_upper']))and Fraction(a['one_basis_10M_union_upper'])==min(1,10_000_000*x),'one basis')
        upper+=x;source.append(dict(basis=b,certificate_sha256=sha(f),graph_sha256=sha(g),per_memory=str(x)))
    j=min(1,10_000_000*upper)
    rows.append(dict(distance=dist,source=source,joint_upper=str(j),joint_percent=100*float(j),target_met=j<=Fraction(1,10**23),full_independent_transfer_replayed=False))
 result=dict(passed=True,problem_id=camp['problem_id'],prior_r4_d31_x=dict(receipt_sha256=sha(p),per_memory=str(q),one_basis_joint_upper=str(min(1,10_000_000*q))),rows=rows,scope='Exact rational sum normalization and producer source hashes only; d13 actual graph and d3 short simple block transfer independently verified separately. Full d31/d41 transfer not independently replayed. R5 native RX/MRX assumption distinct from traditional sequence; no hardware target claim.')
 (HERE/'normalization-independent.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
