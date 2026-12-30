"""Cached adaptive recurrent block + sparse expert selection, actual AXIOM checkpoints.
Routes verified primitive prompts by operation family; not internal proprietary MoE.
"""
import argparse,json,math,hashlib,time
from pathlib import Path
import numpy as np
from scipy.special import erf
from gated_recurrent import GatedRecurrentDepthTransformer
from benchmark import load_base,prob,score
from benchmark_r37_stem_composition import BATCH,sha
from benchmark_r37_stem_learned_composition import primitive_inputs,kernel
from benchmark_r39_proof_training import generate,dh,assess

def block(m,x,k):
    b,t=x.shape[:2];causal=np.tri(t,dtype=bool)
    n,_=m.norm(x,k+'.norm1');qkv=m.linear(n,k+'.attn.qkv');q,key,v=qkv.reshape(b,t,3,4,8).transpose(2,0,3,1,4)
    sc=np.where(causal,q@key.swapaxes(-1,-2)/math.sqrt(8),-np.inf);a=np.exp(sc-sc.max(-1,keepdims=True));a/=a.sum(-1,keepdims=True)
    att=(a@v).transpose(0,2,1,3).reshape(b,t,32);x=x+m.linear(att,k+'.attn.out')
    z,_=m.norm(x,k+'.norm2')
    if k!='block1' and m.engine is not None:
        h=np.tanh(m.linear(z,k+'.ffn.input')).reshape(-1,8)
        f=m.engine.features_with_parameters(h,m.w[k+'.ffn.circuit.theta'],m.w[k+'.ffn.coherence']) if k+'.ffn.coherence' in m.w else m.engine.features(h,m.w[k+'.ffn.circuit.theta'])
        if k+'.ffn.residual.weight' in m.w:
            pre=m.linear(h,k+'.ffn.residual');r=pre*.5*(1+erf(pre/math.sqrt(2)));f=np.concatenate((f,r),axis=1)
        return x+m.linear(f.reshape(b,t,-1),k+'.ffn.output')
    h=m.linear(z,k+'.ffn.0');f=h*.5*(1+erf(h/math.sqrt(2)));return x+m.linear(f,k+'.ffn.2')
def logits(m,x):return m.linear(m.norm(x,'norm')[0],'head')
def binary(l):
    l=l[:, -1, 1:3];a=np.exp(l-l.max(axis=1,keepdims=True));a/=a.sum(axis=1,keepdims=True);return a[:,1]
def first(m,x):
    emb=m.w['token.weight'][x]+m.w['position.weight'][:x.shape[1]]
    hid=block(m,block(m,emb,'block1'),'block2')
    return emb,hid,logits(m,hid)
def second(m,emb,hid):
    xin=hid+m.injection*emb
    return logits(m,hid+np.tanh(m.w['recur.gate'])*(block(m,xin,'block2')-xin))
def tables(m):
    x=primitive_inputs();one=[];two=[];err1=err2=0.
    for i in range(0,len(x),BATCH):
        xx=x[i:i+BATCH];e,h,l=first(m,xx);r=second(m,e,h);one.extend(binary(l));two.extend(binary(r))
        old=m.loops;m.loops=1;err1=max(err1,float(np.max(abs(l-m.forward(xx)))));m.loops=2;err2=max(err2,float(np.max(abs(r-m.forward(xx)))));m.loops=old
    assert max(err1,err2)<1e-10
    return np.array(one).reshape(6,8,8,3),np.array(two).reshape(6,8,8,3),[err1,err2]
def adaptive_table(q1,q2,th):return np.where(np.maximum(q1,1-q1)<th,q2,q1)
def actual_sparse(models,mask,th):
    x=primitive_inputs();opids=np.arange(len(x))//192;out=np.empty(len(x));second_calls=0
    for mode in range(2):
        m=models[mode];ids=np.where(np.array([(mask>>o)&1 for o in opids])==mode)[0]
        for j in range(0,len(ids),BATCH):
            idx=ids[j:j+BATCH];e,h,l=first(m,x[idx]);t=binary(l);selected=np.where(np.maximum(t,1-t)<th[mode])[0]
            if len(selected):t[selected]=binary(second(m,e[selected],h[selected]));second_calls+=len(selected)
            out[idx]=t
    return out.reshape(6,8,8,3),second_calls
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    val=generate(706394,True);hold=generate(706395,True);assert not {e for e,x in val}&{e for e,x in hold}
    result={'scope':'separate actual GTC sparse external expert routing and cached recurrent-depth prototype; train primitive only, routing selected on fresh calibration, separate heldout; no physical/multimodal or general LLM claim','calibration_sha256':dh(val),'heldout_sha256':dh(hold),'arms':[]}
    for seed in range(2):
        models=[];alltables=[];identities=[]
        for mode in ('E','P'):
            base,path=load_base(seed,mode);file=a.out/f'panel{seed}-{mode}-gated.npz';w=dict(np.load(file,allow_pickle=False));g=w.pop('recur.gate');m=GatedRecurrentDepthTransformer(w,base.engine,2,.125);m.w['recur.gate']=g
            q1,q2,errors=tables(m);models.append(m);alltables.append((q1,q2));identities.append({'mode':mode,'weights_file':file.name,'sha256':sha(file),'max_logit_errors':errors,'depth1_heldout':assess(hold,prob(q1)),'depth2_heldout':assess(hold,prob(q2))})
        thresholds=(.5,.65,.75,.85,.95,1.01)
        chosen=[]
        for q1,q2 in alltables:
            cand=[(assess(val,prob(adaptive_table(q1,q2,t)))['nll'],t) for t in thresholds];chosen.append(min(cand)[1])
        qE,qP=[adaptive_table(*q,t) for q,t in zip(alltables,chosen)]
        # 64 distinct predeclared operation-type masks. Calibration only.
        candidates=[]
        for mask in range(64):
            table=np.array([qP[i] if mask>>i&1 else qE[i] for i in range(6)])
            candidates.append((assess(val,prob(table))['nll'],mask))
        v,mask=min(candidates)
        actual,extra=actual_sparse(models,mask,chosen);expected=np.array([qP[i] if mask>>i&1 else qE[i] for i in range(6)])
        assert np.max(abs(actual-expected))<1e-12
        full=assess(hold,prob(actual));single=[assess(hold,prob(q)) for q in (qE,qP)];ensemble=assess(hold,prob((qE+qP)/2))
        n=len(primitive_inputs())
        r={'seed':seed,'checkpoints':identities,'thresholds':chosen,'operation_expert_mask':mask,'candidate_masks':len(candidates),'calibration_nll':v,'heldout':full,'single_adaptive_controls':single,'simple_ensemble_control':ensemble,'primitive_prompts':n,'actual_second_loop_prompts':extra,'actual_cached_block_passes':2*n+extra,'full_fixed_two_loop_passes':3*n,'dense_ensemble_block_passes':6*n,'exact_routing_table_max_error':float(np.max(abs(actual-expected)))}
        result['arms'].append(r);(a.out/'receipt-cached-moe.json').write_text(json.dumps(result,indent=2)+'\n');print(seed,mask,chosen,full['word_accuracy'],full['nll'],extra, 'singles',[x['word_accuracy'] for x in single],flush=True)
if __name__=='__main__':main()
