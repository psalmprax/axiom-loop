"""Exact recursive matrix/weight/distance/resource accounting without expanding giant matrices."""
from pathlib import Path
import json,math
P=Path(__file__).parent
def stats(c):
 return dict(n=c['n'],k=c['k'],rankX=len(c['sx']),rankZ=len(c['sz']),check_weight_X=sum(x.bit_count()for x in c['sx']),check_weight_Z=sum(x.bit_count()for x in c['sz']),logical_weight_X=sum(x.bit_count()for x in c['lx']),logical_weight_Z=sum(x.bit_count()for x in c['lz']),max_check_X=max(x.bit_count()for x in c['sx']),max_check_Z=max(x.bit_count()for x in c['sz']),max_logical_X=max(x.bit_count()for x in c['lx']),max_logical_Z=max(x.bit_count()for x in c['lz']),distance_lower=c['distance_lower'])
def combine(a,b):
 n=a['n']*b['n'];k=a['k']*b['k'];out=dict(n=n,k=k,distance_lower=[a['distance_lower'][i]*b['distance_lower'][i]for i in (0,1)])
 for axis in ('X','Z'):
  out['rank'+axis]=b['n']*a['rank'+axis]+a['k']*b['rank'+axis]
  out['check_weight_'+axis]=b['n']*a['check_weight_'+axis]+b['check_weight_'+axis]*a['logical_weight_'+axis]
  out['logical_weight_'+axis]=a['logical_weight_'+axis]*b['logical_weight_'+axis]
  out['max_check_'+axis]=max(a['max_check_'+axis],b['max_check_'+axis]*a['max_logical_'+axis])
  out['max_logical_'+axis]=a['max_logical_'+axis]*b['max_logical_'+axis]
 assert out['rankX']+out['rankZ']==n-k
 return out
def run(gauged=False):
 matrices=json.loads((P/('gauged-matrices.json'if gauged else'matrices.json')).read_text());base=matrices['base'];out=[]
 for file in ('search.json','search-14.json'):
  r=json.loads((P/file).read_text());z=r['selected'];seq=z['sequence'];layers=[];current=None
  pattern_expressions=[];prev='G0=1,N0=1' # base one bit; good masks count one, all binary masks 2
  for i,name in enumerate(seq,1):
   b=stats(base[name]);current=b if current is None else combine(current,b);layers.append(dict(layer=i,base=name,**current))
   pattern_expressions.append(dict(layer=i,axis_X=f"G{i}=sum(j=0..{(b['distance_lower'][0]-1)//2}, C({b['n']},j)*(2^N{i-1}-G{i-1})^j*G{i-1}^({b['n']}-j))",axis_Z=f"G{i}=sum(j=0..{(b['distance_lower'][1]-1)//2}, C({b['n']},j)*(2^N{i-1}-G{i-1})^j*G{i-1}^({b['n']}-j))",N=current['n']))
  assert current['n']==z['block_data']and current['k']==z['block_logical']and current['distance_lower']==z['distance_lower']
  blocks=z['blocks'];checks=(current['rankX']+current['rankZ'])*blocks;gates=(current['check_weight_X']+current['check_weight_Z'])*blocks
  assert checks==z['independent_stabilizer_ancillas']
  out.append(dict(mode=r['mode'],sequence=seq,layers=layers,blocks=blocks,data_qubits=z['data'],independent_stabilizer_checks=checks,one_ancilla_per_check=checks,total_data_plus_all_check_ancillas=z['total'],ancilla_reuse_serial_possible='one ideal ancilla per simultaneously processed block; greatly increased depth; no hardware claim',ideal_full_round_CNOTs=gates,ideal_full_round_ancilla_preparations=checks,ideal_full_round_ancilla_measurements=checks,maximum_stabilizer_weight=max(current['max_check_X'],current['max_check_Z']),source_gate_fault_scope='ideal check extraction only; no flag/cat ancillas or noisy high-weight check protection; serial CNOT depth upper is gate count',distance_lower=current['distance_lower'],analytic_pattern_coverage=dict(initial='G0=1,N0=1 per axis',recurrence=pattern_expressions,all_binary_masks_per_block=f"2^{current['n']}",aggregate_raw_binary_masks_per_axis=f"2^{z['data']}",not_literal_enumeration=True)))
 # Actual already-certified shallow alternative using GTC base and H8.
 alternative=None
 if gauged:
  from search import scaled_tail,SCALE,ceildiv
  a=combine(stats(base['GTC-k16']),stats(base['H8']));blocks=ceildiv(10_000_000,a['k'])
  q=[scaled_tail(255,1,scaled_tail(64,t,SCALE//1000,True))for t in (4,3)]
  alternative=dict(sequence=['GTC-k16','H8'],block=a,blocks=blocks,data_qubits=a['n']*blocks,one_ancilla_per_check=(a['n']-a['k'])*blocks,total=(2*a['n']-a['k'])*blocks,ideal_full_round_CNOTs=blocks*(a['check_weight_X']+a['check_weight_Z']),maximum_stabilizer_weight=max(a['max_check_X'],a['max_check_Z']),joint_error_upper_scaled=blocks*sum(q),scale=SCALE,scope='Two-layer practical-footprint/extraction alternative, same ideal data-only noise as search.')
 result=dict(passed=True,candidates=out,shallow_alternative=alternative,scope='Recursive stabilizer and logical masks given by explicit base matrices and blockwise disjoint tensor placement. Rank n−k and all lifted commutation follow from binary dual pairing; gate and ancilla counts are logical ideal extraction accounting, not measured hardware schedule.')
 (P/('accounting-gauged.json'if gauged else'accounting.json')).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 for c in out:print(c['mode'],c['ideal_full_round_CNOTs'],c['maximum_stabilizer_weight'],c['total_data_plus_all_check_ancillas'])
if __name__=='__main__':run();run(True)
