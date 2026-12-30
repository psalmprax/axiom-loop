"""Preserve baseline exactly at initialization; learned recurrent residual gate."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from gated_recurrent import GatedRecurrentDepthTransformer,AdamW
from benchmark import ROOT,load_base,score,adaptive,finite_diff,digest
from benchmark_r37_stem_composition import arrays,BATCH,sha
from benchmark_r37_stem_learned_composition import primitive_rows,kernel
from benchmark_r39_proof_training import generate,dh,assess
def run(a):
    rows=primitive_rows();x,y,mask=arrays(rows);rng=np.random.default_rng(706391);val=generate(706392,True);hold=generate(706393,True);idx=rng.integers(0,len(x),(a.steps,BATCH))
    report={'scope':'actual R46 ZZ warm-start shared recurrent gated residual; zero initial gate exactly preserves logits; independent fresh expression test, matched prior fixed-depth controls','steps':a.steps,'validation_sha256':dh(val),'heldout_sha256':dh(hold),'indices_sha256':digest(idx),'arms':[]}
    a.out.mkdir(parents=True,exist_ok=True)
    for i in map(int,a.seeds.split(',')):
        for mode in ('E','P'):
            base,path=load_base(i,mode);m=GatedRecurrentDepthTransformer(base.w,base.engine,2,.125,False)
            # Exact warm-start parity, unlike ungated recurrence.
            err=float(np.max(abs(base.forward(x[:16])-m.forward(x[:16]))));assert err<1e-12
            # Verify analytic recurrence gradients at nonzero gate and restore.
            m.w['recur.gate'][:]=.12
            fd=finite_diff(m,x[:2],y[:2],mask[:2]) if i==0 and mode=='E' else None
            if fd:
                key='recur.gate';loss,g=m.loss_grad(x[:2],y[:2],mask[:2]);errs=[]
                for j in (0,5,20,31):
                    w=m.w[key];v=w[j];w[j]=v+1e-5;la=m.loss_grad(x[:2],y[:2],mask[:2])[0];w[j]=v-1e-5;lb=m.loss_grad(x[:2],y[:2],mask[:2])[0];w[j]=v;errs.append(abs(g[key][j]-(la-lb)/2e-5))
                fd['gate_checks']=len(errs);fd['gate_max_error']=max(errs);assert max(errs)<1e-5
            m.w['recur.gate'][:]=0
            initial=score(m,val);warm=score(base,hold);opt=AdamW(m.w);best=(initial['nll'],0,{k:v.copy() for k,v in m.w.items()});tic=time.perf_counter()
            for step in range(a.steps):
                ii=idx[step];loss,g=m.loss_grad(x[ii],y[ii],mask[ii]);opt.update(m.w,g,.00035)
                if (step+1)%max(1,a.steps//2)==0 or step+1==a.steps:
                    vm=score(m,val)
                    if vm['nll']<best[0]:best=(vm['nll'],step+1,{k:v.copy() for k,v in m.w.items()})
            m.w=best[2];fixed=score(m,hold);old=m.loops;m.loops=1;t1,k1=kernel(m);m.loops=old
            choices=[]
            for th in (.5,.65,.75,.85,.95,1.01):
                _,k,added=adaptive(m,th,t1);choices.append((assess(val,k)['nll'],th,added))
            _,th,added=min(choices);_,k,added=adaptive(m,th,t1)
            rec={'panel':i,'mode':mode,'tag':'gated_recurrent','source_checkpoint':str(path.relative_to(ROOT)),'source_checkpoint_sha256':sha(path),'parameter_count':sum(v.size for v in m.w.values()),'updates':a.steps,'block_passes_per_example':3*a.steps,'training_seconds':time.perf_counter()-tic,'warm_baseline':warm,'initial_logit_error':err,'fixed_depth_heldout':fixed,'best_step':best[1],'gradient_checks':fd,'gate_mean_abs':float(np.mean(abs(np.tanh(m.w['recur.gate'])))),'adaptive':{'threshold':th,'validation_candidates':choices,'heldout':assess(hold,k),'primitive_prompts':len(x),'extra_recomputed_prompts':added,'executed_block_passes':2*len(x)+3*added,'full_fixed_two_loop_block_passes':3*len(x)}}
            pathout=a.out/f'panel{i}-{mode}-gated.npz';np.savez_compressed(pathout,**m.w);rec['weight_sha256']=sha(pathout);rec['file']=pathout.name
            report['arms'].append(rec);(a.out/'receipt-gated.json').write_text(json.dumps(report,indent=2)+'\n');print(i,mode,best[1],fixed['word_accuracy'],fixed['nll'],rec['adaptive']['heldout']['word_accuracy'],rec['gate_mean_abs'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--steps',type=int,default=48);p.add_argument('--seeds',default='0,1');run(p.parse_args())
