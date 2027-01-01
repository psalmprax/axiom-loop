"""Device-native full categorical posterior decoder, independent holdout."""
from pathlib import Path
import argparse,json,hashlib,time
import numpy as np
from topology import HERE,ROOT,BIN
from hardware import native,decoder,upper95
from routed_stim import convert
from faults import signatures,masks,decode_safely
from campaign import read_binary,scaled
from axiom_gtc.hardware_posterior import posterior

def one(arch,b,shots):
    f=ROOT/"r9/binaries"/f"sherbrooke-{b}3.qpy" if arch==-1 else BIN/f"rotated-{b}3-p{arch}.qpy"
    if not f.exists():f=f.with_suffix(".qpy.xz")
    src=native(b,3);c=convert(read_binary(f),src)
    locs,_,n,obs=signatures(c)
    start=time.monotonic();matrix,dec,receipt=posterior(locs,n,obs);del matrix
    elapsed=time.monotonic()-start
    ref=decoder(src);rows=[]
    for j,factor in enumerate((1.,1.25)):
        seed=20270315+j*100+(b=="z")
        det,o=scaled(c,factor).compile_detector_sampler(seed=seed).sample(shots,separate_observables=True)
        a=decode_safely(ref,det,obs)
        pred=dec[np.asarray(masks(det),dtype=np.int64)]
        ref_fail=int(np.any(a!=o,axis=1).sum());p_fail=int(np.sum(pred!=o[:,0]))
        rows.append(dict(scale=factor,shots=shots,seed=seed,reference_failures=ref_fail,posterior_failures=p_fail,
                         posterior_upper95=upper95(p_fail,shots)))
    return dict(architecture=arch,basis=b,distribution=receipt,elapsed_seconds=elapsed,rows=rows,
                decision_sha256=hashlib.sha256(dec.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--shots",type=int,default=32768)
    a=p.parse_args();rows=[]
    for arch in (-1,0,1):
        for b in "xz":
            r=one(arch,b,a.shots);rows.append(r);print(arch,b,r["distribution"],r["rows"],flush=True)
            a.out.write_text(json.dumps(dict(scope="Float64 joint categorical posterior of offline historical snapshot; frozen decoder on independent noise drift holdout; not an exact risk certificate.",rows=rows),indent=2)+"\n")
