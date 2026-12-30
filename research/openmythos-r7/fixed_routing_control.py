"""Ablate recurrence from sparse expert selection under identical calibration/test."""
import json,argparse
from pathlib import Path
import numpy as np
from benchmark import load_base,prob
from benchmark_r37_stem_composition import sha,OPS,op
from benchmark_r37_stem_learned_composition import kernel
from benchmark_r39_proof_training import generate,dh,assess
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',required=True,type=Path);args=a.parse_args();val=generate(706394,True);hold=generate(706395,True)
    result={'calibration_sha256':dh(val),'heldout_sha256':dh(hold),'arms':[]}
    for seed in range(2):
        for kind in ('warm','fixed'):
            ts=[];files=[]
            for mode in ('E','P'):
                base,source=load_base(seed,mode);p=source
                if kind=='fixed':p=args.out/f'panel{seed}-{mode}-fixed.npz';base.w=dict(np.load(p,allow_pickle=False))
                t,k=kernel(base);ts.append(t);files.append({'mode':mode,'checkpoint':p.name,'sha256':sha(p)})
            candidates=[]
            for b in range(64):
                t=np.array([ts[1][i] if (b>>i)&1 else ts[0][i] for i in range(6)])
                candidates.append((assess(val,prob(t))['nll'],b))
            _,b=min(candidates);t=np.array([ts[1][i] if b>>i&1 else ts[0][i] for i in range(6)])
            r={'seed':seed,'kind':kind,'checkpoint_files':files,'mask':b,'heldout':assess(hold,prob(t)),'singles':[assess(hold,prob(t)) for t in ts],'ensemble':assess(hold,prob((ts[0]+ts[1])/2)),'block_passes':2*1152}
            result['arms'].append(r);(args.out/'receipt-fixed-routing.json').write_text(json.dumps(result,indent=2)+'\n');print(seed,kind,b,r['heldout']['word_accuracy'],r['heldout']['nll'],flush=True)
    words=np.empty((6,8,8,3))
    for j,k in enumerate(OPS):
        for a in range(8):
            for b in range(8):
                r=op(k,a,b)
                words[j,a,b]=[(r>>2)&1,(r>>1)&1,r&1]
    result['independent_symbolic_exact']=assess(hold,prob(words));(args.out/'receipt-fixed-routing.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__': main()
