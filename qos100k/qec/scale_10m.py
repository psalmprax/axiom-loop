"""Exact 10-million logical memory union certificates; no simulated physical-width claim."""
from fractions import Fraction
from pathlib import Path
import json,hashlib
from graph_bound import make_circuit,graph_from_dem
from graph_count_tight import count_bound
from graph_tight import upper_decimal
from validate_qec import css_census,step

N=10_000_000
rows=[]
for d in (13,15,17):
    best=[]
    for basis in 'xz':
        c=make_circuit(basis,d);_,edges,_=graph_from_dem(c)
        trials=[count_bound(c,d,edges,t) for t in (16,20,24,28,32,40)]
        proof,p=min(trials,key=lambda p:p[1]);best.append(p)
        print(d,basis,upper_decimal(N*p),flush=True)
        rows.append(dict(d=d,basis=basis,physical_per_logical=len(c.get_final_qubit_coordinates()),physical_for_10m=N*len(c.get_final_qubit_coordinates()),
                     per_memory_upper=upper_decimal(p),joint_one_basis_upper=upper_decimal(min(1,N*p)),
                     joint_one_basis_meets_0_05_percent=N*p<Fraction(1,2000),proof=proof))
    joint=N*sum(best)
    rows[-1]['both_bases_union_upper']=upper_decimal(min(1,joint))
    rows[-1]['both_bases_meet_0_05_percent']=joint<Fraction(1,2000)
    rows[-1]['both_bases_exact_sha256']=hashlib.sha256(f'{joint.numerator}/{joint.denominator}'.encode()).hexdigest()
    print('both',d,upper_decimal(joint),flush=True)
probs=(Fraction(999,1000),Fraction(1,3000),Fraction(1,3000),Fraction(1,3000))
css=[]
counts=css_census()
for level in range(1,4):
    probs=step(probs,counts)
    q=1-probs[0]
    upper=N*q
    css.append(dict(level=level,physical_data_per_logical=7**level,physical_data_for_10m=N*7**level,
         per_logical_any_pauli_upper=upper_decimal(q),joint_10m_failure_union_upper=upper_decimal(min(1,upper)),
         joint_meets_0_05_percent=upper<Fraction(1,2000),
         logical_probability_sha256=hashlib.sha256(f'{q.numerator}/{q.denominator}'.encode()).hexdigest()))
out={'scope_graph':'Independent X/Z data p=1/1000 each, readout p=1/1000; ideal gates/reset; graphlike rotated memory and uniform min-cardinality decoding, separate X/Z circuits. Tiled modeled resources only, not a billions-qubit physical simulation.',
     'scope_css':'Independent single-shot data depolarizing p=1/1000; ideal syndrome/recovery, concatenated Steane CSS; exact independent-block algebra, not physical gates or hardware.',
     'logical_blocks':N,'graph_rows':rows,'css_rows':css}
Path(__file__).with_name('scale_10m_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
