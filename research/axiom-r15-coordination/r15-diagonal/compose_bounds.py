"""Conservative conditional accepted-output bounds for paid R15 phase+detector."""
import json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1];p=root/'r15-diagonal'
g=json.load(open(p/'receipt.json'));d=json.load(open(root/'r15-qec/result/batched-detector-receipt.json'))['selected'];r14=json.load(open(root/'AXIOM-R14/r14-qec/result/full-layer-resource-projection.json'))
N=g['total_gate_idle_locations']+d['locations'];cx=g['gate_counts']['CX']+g['gate_counts']['CZ']+d['CX_CZ'];prev=r14['worst_layer_locations'];rows=[]
for prob in (1e-10,1e-9,1e-8):
 pristine=math.exp(N*math.log1p(-prob));b=math.comb(N,2)*prob**2/pristine;abort_gate=g['total_gate_idle_locations']*prob*math.exp((N-1)*math.log1p(-prob))
 old=r14['conditional_bad_upper'][f'{prob:.0e}']['bad_given_acceptance_upper']
 rows.append({'p':prob,'clean_path_acceptance_lower':pristine,'gate_single_fault_abort_lower':abort_gate,'conditional_uncontained_upper':b,'R14_projection_upper':old,'upper_bound_ratio_old_over_new':old/b})
o={'phase_layer_locations':g['total_gate_idle_locations'],'terminal_detector_locations':d['locations'],'combined_locations':N,'combined_ticks':g['ticks']+d['ticks'],'combined_CX_CZ':cx,'peak_wires':d['peak_wires'],'phase_layer_structurally_covered_single_branches':g['elementary_uniform_Pauli_branches'],'detector_exhaustively_replayed_branches':d['branches'],'R14_worst_full_layer_projected_locations':prev,'location_reduction':1-N/prev,'CX_CZ_reduction':1-cx/r14['worst_layer_CX_CZ'],'uniform_independent_conditional_bounds':rows,'scope':'New exact 78-phase schedule + discrete verified compressed detector; phase-layer faults covered by local support/trace proof, detector-only faults exhaustively classified. All >=2 faults charged bad. R14 old comparison is a worst-path resource projection and bound, not a measured physical logical rate.'}
(p/'composite-receipt.json').write_text(json.dumps(o,indent=2));print(json.dumps(o,indent=2))
