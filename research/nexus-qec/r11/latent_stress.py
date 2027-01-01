"""Explicit synthetic temporally correlated common-mode burst/leakage surrogate.
Not a qutrit simulator, physical leakage channel, or fitted device model.
"""
import argparse,json
from fractions import Fraction
from itertools import product
from pathlib import Path
import numpy as np
import stim
from async_trial import BIN
from campaign import read_binary
from hardware import native,upper95
from routed_stim import convert
from faults import signatures,masks
from axiom_gtc.hardware_posterior import posterior

def weights(p,recover):
    if not (0<=p<=1 and 0<=recover<=1):raise ValueError("latent channel")
    out={}
    for path in product((0,1),repeat=3):
        q=Fraction(1);prev=0
        for bit in path:
            prob=p if prev==0 else 1-recover
            q*=prob if bit else 1-prob
            prev=bit
        out[path]=q
    if sum(out.values())!=1:raise ValueError("trajectory census")
    return out

def stressed(c,path):
    total=sum(len(op.targets_copy())//2 for op in c if op.name=="CX")
    count=0;out=stim.Circuit()
    for op in c:
        active=path[min(2,3*count//max(1,total))]
        if op.name in {"PAULI_CHANNEL_1","DEPOLARIZE1","DEPOLARIZE2","X_ERROR","Y_ERROR","Z_ERROR"}and active:
            a=[v*1.6 for v in op.gate_args_copy()]
            if sum(a)>1:raise ValueError("simplex")
            out.append(op.name,op.targets_copy(),a)
        else:out.append(op)
        if op.name=="CX":
            ids=[t.value for t in op.targets_copy()]
            if active:
                for a,b in zip(ids[::2],ids[1::2]):out.append("E",[stim.target_z(a),stim.target_z(b)],.003)
            count+=len(ids)//2
    return out

def run(shots):
    rows=[]
    for arch,pol in ((-1,"original"),(1,"all")):
        for b in "xz":
            c=convert(read_binary(BIN/f"async-a{arch}-{pol}-{b}.qpy"),native(b,3));loc,_,n,o=signatures(c)
            mat,dec,_=posterior(loc,n,o);del mat
            for recovery in (Fraction(1,10),Fraction(4,5)):
                w=weights(Fraction(1,50),recovery)
                counts=np.random.default_rng(311771).multinomial(shots,[float(v)for v in w.values()])
                bad=0
                for j,(path,k)in enumerate(zip(w,counts)):
                    if k:
                        a,y=stressed(c,path).compile_detector_sampler(seed=311780+j+(b=="z")).sample(int(k),separate_observables=True)
                        bad+=int(np.sum(dec[np.asarray(masks(a),dtype=np.int64)]!=y[:,0]))
                r=dict(architecture=arch,policy=pol,basis=b,recovery=str(recovery),shots=shots,failures=bad,upper95=upper95(bad,shots),path_census={str(k):int(v)for k,v in zip(w,counts)})
                rows.append(r);print(r,flush=True)
    return rows
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--shots",type=int,default=16384);a=p.parse_args()
    a.out.write_text(json.dumps(dict(scope="synthetic 3-stage common-mode latent burst surrogate, P(entry)=.02, active Pauli x1.6 plus ZZ; no actual leakage fidelity claim",rows=run(a.shots)),indent=2)+"\n")
