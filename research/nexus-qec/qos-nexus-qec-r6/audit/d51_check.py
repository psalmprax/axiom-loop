"""New d51 source physical contract and rational risk/resource normalization."""
from r5_release import *
def main():
 d=ROOT/'qos-nexus-qec-r6/certificate';u=Fraction(0);rows=[]
 for b in 'xz':
    p=d/f'optimized-{b}51.json';g=d/f'optimized-graph-{b}51.json';r=json.loads(p.read_bytes());z=json.loads(g.read_bytes())
    req(r['new_graph_sha256']==sha(g)and r['native_source_sha256']==sha(d/'block_transfer.cpp'),'source pins')
    c,counts=noisify(direct_ideal(b,51));ch=hashlib.sha256(str(c).encode()).hexdigest()
    req(ch==r['r1_circuit_sha256']==z['circuit_sha256'] and counts==r['physical_location_census'],'actual physical noise')
    cats={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15};cnt={1:0,3:0,15:0}
    for op in c:
      if op.name in cats:
        req(op.gate_args_copy()==[.001],'fixed error p')
        dm=cats[op.name];cnt[dm]+=len(op.targets_copy())//(2 if dm==15 else 1)
    req({str(k):v for k,v in cnt.items()}==r['projection']['categorical_location_counts'],'categorical locations')
    q=Fraction(r['per_memory_upper']);req(q==min(1,Fraction(r['finite_upper'])+Fraction(r['tail_upper'])),'proof arithmetic')
    req(Fraction(r['tail_upper'])==min(Fraction(r['old_unfocused_tail_upper']),Fraction(r['terminal_focused_tail_upper'])),'tail choice')
    req(min(1,10_000_000*q)==Fraction(r['one_basis_10M_union_upper']),'union normalization')
    req(r['physical_qubits']==len(c.get_final_qubit_coordinates())==2*51**2-1,'resource')
    u+=q;rows.append(dict(basis=b,certificate_sha256=sha(p),graph_sha256=sha(g),circuit_sha256=ch,per_memory_upper=str(q),actual_location_counts=counts,categorical_locations=cnt))
 joint=min(1,10_000_000*u);out=dict(passed=True,rows=rows,joint_upper=str(joint),joint_percent=100*float(joint),physical_wires=10_000_000*(2*51**2-1),target_met=joint<=Fraction(1,10**23),scope='Actual d51 native RX/MRX independent full operation/idle/reset/readout Pauli circuit reconstructed and exact producer source arithmetic/pins verified; no independent full transfer, hardware or physical error claim.')
 (HERE/'d51-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
