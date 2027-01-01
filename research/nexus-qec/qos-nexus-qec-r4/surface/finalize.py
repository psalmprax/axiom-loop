import argparse,hashlib,json
from pathlib import Path
from fractions import Fraction as F
from graph_bound import make_circuit,graph_from_dem
from precision_walk import SOURCE_PINS,upper_decimal
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def finalize(base,campaign):
    previous=base.parents[1]/'qos-nexus-qec-r3/surface/receipt.json'
    rows=[]
    for f in ('smaller.json','runs.json'):
        p=base/f
        if not p.exists():continue
        for row in json.loads(p.read_text())['rows']:
            d=row['distance'];basis=row['basis'];c=make_circuit(basis,d);dem,es,_=graph_from_dem(c)
            assert len(c.get_final_qubit_coordinates())==2*d*d-1==row['qubits_per_logical']
            assert F(row['upper'])==F(row['finite_upper'])+F(row['tail_upper'])
            assert F(row['finite_upper'])==sum(F(v) for _,v in row['terms'])
            rows.append(dict(row,circuit_sha256=hashlib.sha256(str(c).encode()).hexdigest(),dem_sha256=hashlib.sha256(str(dem).encode()).hexdigest(),detectors=c.num_detectors,graph_edges=len(es)))
    out=[]
    for d in sorted({r['distance'] for r in rows}):
        rr=[r for r in rows if r['distance']==d];assert {r['basis'] for r in rr}=={'x','z'} and len(rr)==2
        q=sum(F(r['upper']) for r in rr)*10_000_000
        assert F(rr[-1]['joint_10m'])==q
        out.append(dict(distance=d,qubits_per_logical=2*d*d-1,modeled_physical_qubits=(2*d*d-1)*10_000_000,joint_probability=str(q),joint_probability_upper=upper_decimal(q),target_met=q<=F(1,10**23),both_basis=rr))
    for k,v in SOURCE_PINS.items():assert sha(base.parents[1]/'qos-nexus-qec-r3/surface/frozen-r2'/k)==v
    files=[f for f in ('precision_walk.py','test_precision.py','tests.log','runs.json','smaller.json','finalize.py') if (base/f).exists()]
    cp=json.loads(campaign.read_text()) if campaign else None
    return dict(scope='Repeated phenomenological independent X/Z data and readout p=.001, gates/reset ideal, d rounds. No cross-contract substitution or hardware claim.',target='1/10^23',logical_qubits=10_000_000,campaign=cp,campaign_sha256=sha(campaign) if campaign else None,prior_r3_receipt_sha256=sha(previous),source_pins=SOURCE_PINS,files={f:sha(base/f) for f in files},rows=out,chosen=min((r['distance'] for r in out if r['target_met']),default=None),passed=any(r['target_met'] for r in out),fresh_native_shots=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path);a=p.parse_args()
    base=Path(__file__).resolve().parent
    receipt=finalize(base,a.campaign)
    (base/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print([(r['distance'],r['joint_probability_upper'],r['target_met']) for r in receipt['rows']])
