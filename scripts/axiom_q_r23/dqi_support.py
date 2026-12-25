import sys,json,time,hashlib
from pathlib import Path
import kickmix as km
from dqi.verify_submission_dqi import FieldTables
from apedp_dyn.phase_contract import certify_phase
from apedp_dyn.pivot_certificate import lower_macros
from axiom_loop.quantum.support_phase import compile_support
from dqi_affine import legal_table

def run(b,n,mode_only=None):
    m=(1<<b)-1;F=FieldTables(km.GF2Field(b));table=legal_table(b,n);name=f'gf{1<<b}-n{n}'
    results=[]
    for mode in ((mode_only,) if mode_only else ('chain','borrowed')):
        t=time.time();lines,rep=compile_support(F,b,n,m,mode=mode)
        lowered,macro_proof=lower_macros(lines,rep.pop('macros'),m*b);proof=certify_phase(lowered,b*n,m*b,table,max_width=18);rep['macro_proof']=macro_proof;assert proof['status'].startswith('EXACT'),proof
        p=Path(f'r23/{name}-support-{mode}.kmb')
        c=km.Circuit('\n'.join(lines)+'\n');c.to_file(p,format='kmb')
        assert c.num_qubits==rep['qubits'],(c.num_qubits,rep)
        rep.update(proof=proof,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),instructions=len(c),seconds=time.time()-t,
          objective=rep['qubits']**2*rep['expected_toffoli'])
        print(name,rep,flush=True);results.append(rep)
    Path(f'r23/{name}-support{'-'+mode_only if mode_only else ''}.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else None)
