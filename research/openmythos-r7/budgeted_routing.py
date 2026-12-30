"""Fresh budgeted adaptive-depth/expert pilot; actual cached execution and fixed controls."""
import argparse,json
from pathlib import Path
import numpy as np
from cached_moe import tables,adaptive_table,actual_sparse
from gated_recurrent import GatedRecurrentDepthTransformer
from benchmark import load_base,prob
from benchmark_r37_stem_composition import sha
from benchmark_r37_stem_learned_composition import primitive_inputs
from benchmark_r39_proof_training import generate,dh,assess
def run(a):
    val=generate(706397,True);hold=generate(706398,True);assert not {e for e,x in val}&{e for e,x in hold}
    result={'calibration_sha256':dh(val),'heldout_sha256':dh(hold),'scope':'new calibration/test after fixed threshold experiment; choose expert mask on depth1/2 full validation, choose separate thresholds under fixed extra-loop prompt budgets, execute only selected expert and cached recurrent loop; no physical model claim','arms':[]}
    n=len(primitive_inputs());thresholds=(.5,.65,.75,.85,.95,1.01)
    for seed in range(2):
        models=[];ts=[];ident=[]
        for mode in ('E','P'):
            base,path=load_base(seed,mode);file=a.out/f'panel{seed}-{mode}-gated.npz';w=dict(np.load(file,allow_pickle=False));g=w.pop('recur.gate');m=GatedRecurrentDepthTransformer(w,base.engine,2,.125);m.w['recur.gate']=g
            q1,q2,errors=tables(m);models.append(m);ts.append((q1,q2));ident.append({'mode':mode,'checkpoint':file.name,'sha256':sha(file),'cached_logits_errors':errors})
        # Select a single sparse operation-type expert mask using calibration fixed-depth-2 models.
        _,mask=min((assess(val,prob(np.array([ts[(b>>i)&1][1][i] for i in range(6)])))['nll'],b) for b in range(64))
        panels=[]
        for budget in (0.,.25,.5,1.):
            options=[]
            for e in thresholds:
                for p in thresholds:
                    th=[e,p];table=[];cnt=0
                    for i in range(6):
                        mode=(mask>>i)&1;q1,q2=ts[mode]
                        take=np.maximum(q1[i],1-q1[i])<th[mode];cnt+=int(take.sum());table.append(np.where(take,q2[i],q1[i]))
                    if cnt<=budget*n:
                        score=assess(val,prob(np.array(table)))['nll'];options.append((score,cnt,e,p))
            _,cnt,e,p=min(options);actual,extra=actual_sparse(models,mask,[e,p]);assert extra==cnt
            held=assess(hold,prob(actual));panels.append({'budget_fraction':budget,'thresholds':[e,p],'extra_loops':extra,'active_block_passes':2*n+extra,'heldout':held,'accepted_calibration_options':len(options)})
        row={'seed':seed,'mask':mask,'checkpoints':ident,'panels':panels,'single_depth2_controls':[assess(hold,prob(q2)) for q1,q2 in ts]}
        result['arms'].append(row);(a.out/'receipt-budgeted.json').write_text(json.dumps(result,indent=2)+'\n')
        print(seed,mask,[(p['budget_fraction'],p['extra_loops'],p['heldout']['word_accuracy'],p['heldout']['nll']) for p in panels],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);run(p.parse_args())
