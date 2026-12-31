"""Local QOS modeled protected-memory commands, not physical hardware control."""
import argparse,json,math,sys
from fractions import Fraction
from .validate_qec import css_census,step,ceil_decimal,surface,upper
import numpy as np
from .validate_qec import css_decoder
import hashlib

def ideal(blocks,p,levels,shots,seed):
    if not 1<=blocks<=100000 or not 1<=levels<=3 or not 1<=shots<=100 or p<=0 or p>=Fraction(1,2):raise ValueError('capacity/noise model')
    if p.denominator*3>2**32-1:raise ValueError('probability denominator limit')
    total=blocks*7**levels*shots
    if total>100_000_000:raise ValueError('physical draw budget')
    rng=np.random.default_rng(seed)
    table=np.array([css_decoder([(i>>(2*j))&3 for j in range(7)]) for i in range(4**7)],np.uint8)
    census=css_census();probs=(1-p,p/3,p/3,p/3)
    for _ in range(levels):probs=step(probs,census)
    q=1-probs[0];joint=min(Fraction(1),blocks*q)
    failures=0;ec=0;h=hashlib.sha256()
    for _ in range(shots):
        u=rng.integers(0,p.denominator*3,size=[blocks]+[7]*levels,dtype=np.uint32)
        a=np.where(u<p.numerator*3,u%3+1,0).astype(np.uint8);ec+=int(np.count_nonzero(a))
        for _ in range(levels):
            keys=np.zeros(a.shape[:-1],dtype=np.uint16)
            for j in range(7):keys|=a[...,j].astype(np.uint16)<<(2*j)
            a=table[keys]
        failures+=int(np.count_nonzero(a)>0);h.update(a.tobytes())
    return {'scope':'independent one-step data Pauli depolarizing noise with perfect CSS recovery, no noisy gates/readout; exact mathematical joint bound and separate empirical draws','logical_blocks':blocks,'levels':levels,'physical_data_wires_per_run':blocks*7**levels,'actual_runs':shots,'physical_draws':total,'physical_nonzero':ec,'joint_empirical_failures':failures,'logical_output_sha256':h.hexdigest(),'p':str(p),'seed':seed,'one_block_any_pauli_upper':ceil_decimal(q),'joint_failure_union_upper':ceil_decimal(joint),'joint_target_lt_0_05_percent':joint<Fraction(1,2000)}

def graph_memory(blocks,d):
    if type(blocks)is not int or not 1<=blocks<=10_000_000 or d not in (9,11,13,15,17):raise ValueError('graph memory proof budget')
    # Archived reproducible proof modules support direct execution from their directory.
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).parent))
    try:
        from graph_bound import make_circuit,graph_from_dem
        from graph_count_tight import count_bound
        rows=[];total=Fraction(0)
        for basis in 'xz':
            c=make_circuit(basis,d);_,edges,_=graph_from_dem(c);row,val=count_bound(c,d,edges,28 if d>=15 else 40)
            total+=val;rows.append({'basis':basis,'distance':d,'physical_per_logical':len(c.get_final_qubit_coordinates()),'per_logical_upper':ceil_decimal(val),'proof_sha256':row['exact_sha256']})
        bound=min(Fraction(1),total*blocks)
        return {'scope':'graphlike independent data and readout p=.001 per round; ideal gate/reset separate X/Z memory, uniform minimum-cardinality decoding; not full circuit-level universal fault tolerance','logical_blocks':blocks,'distance':d,'physical_modeled_qubits_per_basis':blocks*rows[0]['physical_per_logical'],'both_basis_union_upper':ceil_decimal(bound),'joint_target_lt_0_05_percent':bound<Fraction(1,2000),'rows':rows}
    finally:sys.path.pop(0)
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('css');s.add_argument('--logical-blocks',type=int,default=100000);s.add_argument('--p',default='1/1000');s.add_argument('--levels',type=int,default=2);s.add_argument('--runs',type=int,default=1);s.add_argument('--seed',type=int,default=81200)
    t=sub.add_parser('surface');t.add_argument('--basis',choices=('x','z'),required=True);t.add_argument('--distance',type=int,default=7);t.add_argument('--p',type=float,default=.001);t.add_argument('--shots',type=int,default=10000);t.add_argument('--seed',type=int,default=314159265)
    g=sub.add_parser('graph-bound');g.add_argument('--logical-blocks',type=int,default=100000);g.add_argument('--distance',type=int,default=11)
    a=p.parse_args(argv)
    if a.cmd=='css':r=ideal(a.logical_blocks,Fraction(a.p),a.levels,a.runs,a.seed)
    elif a.cmd=='graph-bound':r=graph_memory(a.logical_blocks,a.distance)
    else:
        if not (a.distance in (3,5,7,9,11,13) and 0<a.p<.05 and 1<=a.shots<=200000):raise ValueError('surface memory budget')
        r=surface(a.basis,a.distance,a.p,a.shots,a.seed);r['one_sided_95_upper']=upper(r['failures'],a.shots,.05);r['scope']='actual circuit-level noisy surface memory of one logical qubit, not a 100k joint certificate'
    print(json.dumps(r,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
