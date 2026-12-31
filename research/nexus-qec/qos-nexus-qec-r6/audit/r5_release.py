"""Rebind independently verified R5 physical noise and exact release normalization."""
from pathlib import Path
import sys,json,hashlib
from fractions import Fraction
HERE=Path(__file__).parent;ROOT=HERE.parents[1];R5=ROOT/'qos-nexus-qec-r5'
sys.path.insert(0,str(R5/'audit'))
from extraction_check import noisify
import stim
def direct_ideal(b,dist):
 src=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=dist,rounds=dist).flattened();ops=list(src)
 h=[i for i,a in enumerate(ops)if a.name=='H'];xs={q.value for q in ops[h[0]].targets_copy()};req(len(h)==2*dist and all(ops[i+1].name=='TICK'and {q.value for q in ops[i].targets_copy()}==xs for i in h),'basis schedule')
 skip=set(h)|{i+1 for i in h};out=stim.Circuit()
 for i,a in enumerate(ops):
  if i in skip:continue
  if a.name in ('R','MR'):
   for q in a.targets_copy():out.append(a.name+('X'if q.value in xs else ''),[q.value])
  else:out.append(a)
 req([str(a)for a in out if a.name in ('DETECTOR','OBSERVABLE_INCLUDE')]==[str(a)for a in src if a.name in ('DETECTOR','OBSERVABLE_INCLUDE')],'record maps')
 return out
from model import req,sha
def main():
 d=R5/'certificate';p=d/'summary.json';claim=R5/'results/admission.json';r=json.loads(p.read_bytes());a=json.loads(claim.read_bytes())
 req(sha(p)=='9edd34358f0ecccdd8d3a480b631eb0c51456febc26f3e3f1d385e65fe45c349','R5 summary external pin')
 req(r['campaign_id']==json.loads((R5/'campaign.json').read_text())['problem_id'],'campaign')
 req(r['extraction_source_sha256']==sha(R5/'extraction/schedule.py'),'extraction source')
 for f,h in r['manifest'].items():
    path=d/f;req(path.is_file()and sha(path)==h,'R5 manifest pin '+f)
 rows=[]
 for q in r['two_basis_unions']:
    dist=q['distance'];u=Fraction(0);per=[]
    for b,f in zip('xz',q['actual_axes_receipts']):
        t=d/f;z=json.loads(t.read_bytes());req(z['basis']==b and z['distance']==dist,'axis')
        c,counts=noisify(direct_ideal(b,dist))
        req(hashlib.sha256(str(c).encode()).hexdigest()==z['r1_circuit_sha256'] and counts==z['physical_location_census'],'actual physical model')
        # All actual noisy instructions must be categorical probabilities p=.001.
        cats={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15};cnt={1:0,3:0,15:0}
        for ins in c:
            if ins.name in cats:
                req(ins.gate_args_copy()==[.001],'p drift')
                dom=cats[ins.name];cnt[dom]+=len(ins.targets_copy())//(2 if dom==15 else 1)
        req({str(k):v for k,v in cnt.items()}==z['projection']['categorical_location_counts'],'categorical counts')
        v=Fraction(z['per_memory_upper']);req(v==min(1,Fraction(z['finite_upper'])+Fraction(z['tail_upper'])),'proof sum')
        req(Fraction(z['one_basis_10M_union_upper'])==min(1,10_000_000*v),'basis normalization')
        req(len(c.get_final_qubit_coordinates())==z['physical_qubits'],'actual patch footprint')
        u+=v;per.append(dict(basis=b,circuit_sha256=z['r1_circuit_sha256'],source_receipt_sha256=sha(t),actual_location_counts=counts,categorical_locations=cnt,per_memory_upper=str(v)))
    joint=min(1,10_000_000*u);req(joint==Fraction(q['two_basis_joint_union_upper'])and q['physical_wires']==10_000_000*(2*dist*dist-1),'two-basis total')
    req(q['target_met']==(joint<=Fraction(1,10**23)),'target boolean')
    rows.append(dict(distance=dist,joint_upper=str(joint),target_met=q['target_met'],physical=q['physical_wires'],actual_per_basis=per))
 req(not r['target_admitted'],'R5 full circuit target failed')
 result=dict(passed=True,prior_summary_sha256=sha(p),prior_release_sha256=sha(claim),prior_problem_id=r['campaign_id'],rows=rows,scope='Actual prior direct native RX/MRX circuit physical categorical model independently reconstructed, exact source pins and arithmetic normalization. No independent full d41 transfer replay, hardware or new target claim.')
 (HERE/'r5-release-independent.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
