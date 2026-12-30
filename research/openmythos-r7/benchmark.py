"""Actual AXIOM recurrent-depth warm-start test, matched controls and calibrated exit."""
import argparse,hashlib,gzip,json,time,sys
from pathlib import Path
import numpy as np
from recurrent_transformer import RecurrentDepthTransformer,AdamW
from benchmark_r37_stem_composition import ROOT,arrays,BATCH,sha
from benchmark_r37_stem_learned_composition import primitive_rows,primitive_inputs,kernel
from benchmark_direction7_causal_stem import make_model
from benchmark_r39_proof_training import generate,dh,assess

def digest(a):return hashlib.sha256(np.asarray(a).astype('<i8').tobytes()).hexdigest()
def prob(table):
    W=np.array([[i>>2&1,i>>1&1,i&1] for i in range(8)])
    return np.prod(np.where(W[None,None,None,:,:],table[:,:,:,None,:],1-table[:,:,:,None,:]),axis=-1)
def adaptive(model,threshold,base_table=None):
    old=model.loops;model.loops=1
    t1,k1=kernel(model) if base_table is None else (base_table,prob(base_table))
    confidence=np.maximum(t1,1-t1).ravel()
    sel=np.where(confidence<threshold)[0]
    out=t1.ravel().copy()
    if len(sel):
        model.loops=2; x=primitive_inputs()[sel]
        logits=np.concatenate([model.forward(x[i:i+BATCH])[:,-1,1:3] for i in range(0,len(x),BATCH)])
        l=logits-logits.max(axis=1,keepdims=True);q=np.exp(l);q/=q.sum(1,keepdims=True);out[sel]=q[:,1]
    model.loops=old
    table=out.reshape(t1.shape);return table,prob(table),len(sel)
def load_base(i,mode):
    master=json.load(gzip.open(ROOT/'benchmarks/coherent_residual_r33/adaptive.json.gz'))
    r=json.loads((ROOT/'benchmarks/r37_stem'/f'common-composed{i}'/'receipt.json').read_text())['rows'][0]
    m,cfg=make_model(master['rows'][i],r,'zz',mode)
    path=ROOT/'benchmarks/direction7_causal/longer'/f'panel{i}-zz-{mode}.npz'
    m.w=dict(np.load(path,allow_pickle=False));return m,path
def score(m,rows):
    return assess(rows,kernel(m)[1])
def finite_diff(m,x,y,mask):
    loss,g=m.loss_grad(x,y,mask);rng=np.random.default_rng(706390)
    errs=[]
    for key in ['block2.attn.qkv.weight','block2.ffn.output.weight','block2.ffn.input.weight','block2.ffn.circuit.theta','token.weight','position.weight']:
        G=g[key]
        for j in range(3):
            idx=np.unravel_index(int(np.argmax(np.abs(G))) if j==0 else rng.integers(G.size),G.shape);w=m.w[key];v=w[idx];h=1e-5
            w[idx]=v+h;a=m.loss_grad(x,y,mask)[0];w[idx]=v-h;b=m.loss_grad(x,y,mask)[0];w[idx]=v
            fd=(a-b)/(2*h);errs.append(abs(float(G[idx])-fd))
    assert max(errs)<1e-5,max(errs)
    return {'checks':len(errs),'max_error':max(errs)}
def run(a):
    rows=primitive_rows();x,y,mask=arrays(rows);rng=np.random.default_rng(706391)
    val=generate(706392,True);hold=generate(706393,True)
    assert not {e for e,x in val}&{e for e,x in hold}
    idx=rng.integers(0,len(x),(a.steps*3//2,BATCH))
    report={'scope':'actual frozen R46 ZZ coherent and product warm-start, shared vs fixed depth, primitive-only training, fresh exact compositional holdout; no physical quantum or general LLM claim','steps':a.steps,'validation_sha256':dh(val),'heldout_sha256':dh(hold),'indices_sha256':digest(idx),'arms':[]}
    a.out.mkdir(parents=True,exist_ok=True)
    for i in map(int,a.seeds.split(',')):
        for mode in ('E','P'):
            base,path=load_base(i,mode); warm=base.forward(x[:4]);old=score(base,hold)
            for tag,loops,beta,untied,steps in [('fixed',1,0.,False,a.steps),('recurrent',2,.125,False,a.steps),('fixed_compute',1,0.,False,len(idx)),('untied',2,.125,True,a.steps)]:
                if tag=='untied' and (mode!='E' or i!=0):continue
                m=RecurrentDepthTransformer(base.w,base.engine,loops,beta,untied)
                if loops==1:assert np.max(abs(m.forward(x[:4])-warm))==0
                fd=None
                if i==0 and mode=='E' and tag=='recurrent':fd=finite_diff(m,x[:2],y[:2],mask[:2])
                init_val=score(m,val);opt=AdamW(m.w); best=(init_val['nll'],0,{k:v.copy() for k,v in m.w.items()});tic=time.perf_counter()
                for step in range(steps):
                    ii=idx[step];loss,g=m.loss_grad(x[ii],y[ii],mask[ii]);opt.update(m.w,g,.00035)
                    if (step+1)%max(1,a.steps//2)==0 or step+1==steps:
                        vm=score(m,val)
                        if vm['nll']<best[0]:best=(vm['nll'],step+1,{k:v.copy() for k,v in m.w.items()})
                elapsed=time.perf_counter()-tic;m.w=best[2];fixed=score(m,hold)
                rec={'panel':i,'mode':mode,'tag':tag,'source_checkpoint':str(path.relative_to(ROOT)),'source_checkpoint_sha256':sha(path),'parameter_count':sum(v.size for v in m.w.values()),'loops':loops,'injection':beta,'untied':untied,'updates':steps,'block_passes_per_example':steps*(1+loops),'training_seconds':elapsed,'warm_baseline':old,'fixed_depth_heldout':fixed,'best_step':best[1],'gradient_checks':fd}
                if tag=='recurrent':
                    # Use validation compositional NLL only to select threshold; no heldout labels.
                    oldloops=m.loops;m.loops=1;t1,k1=kernel(m);m.loops=oldloops
                    th=[]
                    for threshold in (.5,.65,.75,.85,.95,1.01):
                        tb,k,added=adaptive(m,threshold,t1);a0=assess(val,k);th.append((a0['nll'],threshold,added))
                    chosen=min(th);tb,k,added=adaptive(m,chosen[1],t1)
                    rec['adaptive']={'threshold':chosen[1],'validation_candidates':th,'heldout':assess(hold,k),'primitive_prompts':len(x),'extra_recomputed_prompts':added,'executed_block_passes':2*len(x)+3*added,'full_fixed_two_loop_block_passes':3*len(x),'note':'second loop pilot currently recomputes prelude+both recurrent blocks; cost can exceed fixed-depth; no caching advantage claimed'}
                pathout=a.out/f'panel{i}-{mode}-{tag}.npz';np.savez_compressed(pathout,**m.w);rec['weight_sha256']=sha(pathout);rec['file']=pathout.name
                report['arms'].append(rec);(a.out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
                print(i,mode,tag,'best',best[1], 'warm',old['word_accuracy'],'held',fixed['word_accuracy'],fixed['nll'],'adaptive',rec.get('adaptive',{}).get('heldout',{}).get('word_accuracy'),round(elapsed,2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--steps',type=int,default=48);p.add_argument('--seeds',default='0,1');run(p.parse_args())
