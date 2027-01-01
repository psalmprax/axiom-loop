"""Actual certified QDC receipts plus R14 circuit/decoder replay."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import stim
from axiom_loop.vqc.hybrid_integration import compile_boolean,verify_boolean_execution,repetition_trial
HERE=Path(__file__).resolve().parent
QEC=HERE.parents[1]/'nexus-qec'
def compiler():
    n=3
    t=[sum(int(((x&1)!=0 and (x&2)!=0) ^ ((x&4)!=0))<<x for x in range(1<<n)),
       sum(int(((x&1)!=0 and (x&4)!=0) ^ ((x&2)!=0 and (x&4)!=0))<<x for x in range(1<<n))]
    r,p=compile_boolean(dict(schema='axiom.qdc.problem/v1',mode='xor',inputs=n,tables=t),orders=2,max_width=8)
    return dict(replay=verify_boolean_execution(r),receipt=r)

def projected_r14(shots=65536):
    sys.path[:0]=[str(QEC/f'r{x}') for x in (13,12,11,10)]
    from joint_search import read_binary,convert,signatures
    from axiom_gtc.qwp_signed_posterior import IncrementalWalsh
    from axiom_gtc.hardware_mass_bound import projected_locations,quantize,dense_lower,dense_claim
    from apedp_dyn.nexus_hardware_r11 import verify_dense_mass
    rows=[]
    for j,b in enumerate('xz'):
        binary=QEC/'r14'/'binaries'/f'robust-0-{b}.qpy.xz'
        src=QEC/'r14'/'binaries'/f'robust-0-{b}.stim'
        ideal=stim.Circuit.from_file(str(src))
        qc=read_binary(binary);c=convert(qc,ideal)
        loc,_,n,o=signatures(c)
        assert o==1 and n>=10
        chosen=list(range(10));ll=projected_locations(loc,n,chosen)
        p=IncrementalWalsh(len(chosen),ll).transform(1);decision=(p<0).astype(np.uint8)
        q=quantize(ll,1<<31);mass=dense_lower(q,len(chosen)+1,1<<31);claim=dense_claim(mass,decision,1<<31)
        verify_dense_mass(loc,n,chosen,q,decision,1<<31,claim)
        m=1<<len(chosen);loss=1-int(mass.sum())/(1<<31)
        err=float(np.max(abs((mass[:m]-mass[m:])/(1<<31)-p)))
        assert err<=loss+1e-10
        ds,obs=c.compile_detector_sampler(seed=20270101+j).sample(shots,separate_observables=True)
        s=np.sum(ds[:,chosen].astype(np.uint32)<<np.arange(len(chosen),dtype=np.uint32),axis=1)
        raw=int(np.count_nonzero(obs[:,0]));bad=int(np.count_nonzero(decision[s]!=obs[:,0]))
        rows.append(dict(basis=b,shots=shots,physical_circuit_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
            actual_detectors=n,projected_detectors=len(chosen),locations=len(loc),
            raw_errors=raw,decoded_errors=bad,model_mass_enclosure=loss,max_signed_discrepancy=err,
            modeled_projected_bayes_risk=(1-float(np.abs(p).sum()))/2))
    return rows

if __name__=='__main__':
    out=dict(compiler=compiler(),virtual_repetition=repetition_trial(),r14_projected=projected_r14())
    (HERE/'evidence'/'integration.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out['compiler']['replay'],out['virtual_repetition'],out['r14_projected'])
