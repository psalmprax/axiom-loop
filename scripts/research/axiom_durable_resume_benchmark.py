"""Fresh-process hard-interruption replay of the actual LOOP trainee and Q search.

The parent kills the worker with SIGKILL after the real atomic checkpoint
method returns. The new worker resumes from that exact file, not live memory.
No external model weights or held-out labels are fetched.
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time
import os
import shutil

from axiom_loop import checkpoint_io, dreams, model, training_checkpoint as C, vocab

STEPS,BATCH,SEED,BUILD_SEED=24,16,92,37
Q_STEPS,Q_SEED=8,771


def kill_boundary(path):
    # Signal the parent only after the actual atomic write and dir fsync have
    # returned. The process remains stopped until the parent delivers SIGKILL.
    checkpoint_io.atomic_bytes(path,b'after committed checkpoint\n')
    import signal
    os.kill(os.getpid(),signal.SIGSTOP)


def worker(kind,mode,folder):
    if kind=='train':
        import numpy as np
        random.seed(192 if mode!='resume' else 723);np.random.seed(981 if mode!='resume' else 263)
        rows=json.loads((folder/'rows.json').read_text())
        checkpoint=folder/('full.ckpt' if mode=='full' else 'interrupted.ckpt')
        if mode=='interrupt':
            original=C.save
            def save(path,ident,mdl,opt,sched,rng,step,losses,chain,rows):
                original(path,ident,mdl,opt,sched,rng,step,losses,chain,rows)
                if step==12:kill_boundary(folder/'train-ready')
            C.save=save
        trained,loss=model.train(model.build(BUILD_SEED),rows,steps=STEPS,batch=BATCH,seed=SEED,threads=1,
                                 checkpoint=checkpoint,resume=mode=='resume',checkpoint_every=6)
        checkpoint_io.atomic_bytes(folder/(mode+'-train-result.json'),C.canonical({'loss':loss,'model_sha256':C.tensor_digest(trained.state_dict())}))
    else:
        from axiom_loop.quantum import controller
        from axiom_loop.quantum.fixtures import fixture
        path=folder/('full-search.json' if mode=='full' else 'interrupted-search.json')
        if mode=='interrupt':
            original=controller.atomic
            def atomic(p,state):
                original(p,state)
                if len(state.get('events',[]))==3:kill_boundary(folder/'search-ready')
            controller.atomic=atomic
        result=controller.run(fixture('phase_scratch',413),policy='full_egd',budget=Q_STEPS,seed=Q_SEED,checkpoint=path)
        checkpoint_io.atomic_bytes(folder/(mode+'-search-result.json'),C.canonical(result))


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def same(a,b):
    import torch
    if isinstance(a,torch.Tensor):return isinstance(b,torch.Tensor) and torch.equal(a,b)
    if type(a)!=type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(same(v,b[k]) for k,v in a.items())
    if isinstance(a,(list,tuple)):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def semantic(result):
    return [{k:v for k,v in e.items() if k not in ('prior','hash','wall_seconds','cpu_seconds')} for e in result['events']]


def invoke(kind,mode,folder):
    args=[sys.executable,str(Path(__file__).resolve()),str(folder),'--worker',kind,mode]
    t=time.perf_counter()
    if mode!='interrupt':
        subprocess.run(args,check=True,timeout=240)
        return {'seconds':time.perf_counter()-t,'returncode':0}
    child=subprocess.Popen(args)
    try:
        ready=folder/(kind+'-ready');deadline=time.monotonic()+240
        while not ready.is_file():
            if child.poll() is not None:raise RuntimeError('interrupted worker exited before checkpoint')
            if time.monotonic()>deadline:raise TimeoutError('no checkpoint boundary reached')
            time.sleep(.025)
        child.kill();code=child.wait(timeout=10)
        if code!=-9:raise RuntimeError('expected SIGKILL')
    finally:
        if child.poll() is None:child.kill();child.wait()
    return {'seconds':time.perf_counter()-t,'returncode':code}


def main(folder):
    import torch, transformers, numpy as np
    from axiom_loop.domains import nnps
    from axiom_loop.quantum.model import digest
    folder.mkdir(parents=True,exist_ok=False)
    practice=dreams.make(nnps,dreams.Prior(nnps.GRAMMAR),64,.3,random.Random(29017),set())
    bag=random.Random(437)
    rows=[row for e in practice for row in (vocab.sequence('nnps',e['prompt'],e['answer']),
          vocab.bag_sequence('nnps',e['prompt'],bag.choice(nnps.bag_tokens(e['answer']))))]
    if len(practice)!=64:raise RuntimeError('verified practice corpus incomplete')
    checkpoint_io.atomic_bytes(folder/'rows.json',C.canonical(rows))
    timing={}
    for kind in ('train','search'):
        timing[kind]={'full':invoke(kind,'full',folder),'interrupt':invoke(kind,'interrupt',folder)}
        if kind=='train':
            state=C.read(folder/'interrupted.ckpt');assert state['step']==12 and state['rows']==rows
            train_partial_sha=sha(folder/'interrupted.ckpt')
        else:
            state=json.loads((folder/'interrupted-search.json').read_text());assert len(state['events'])==3
            search_partial_sha=sha(folder/'interrupted-search.json')
        timing[kind]['resume']=invoke(kind,'resume',folder)
    a,b=C.read(folder/'full.ckpt'),C.read(folder/'interrupted.ckpt')
    fields={k:same(v,b[k]) for k,v in a.items()};assert all(fields.values()) and a['step']==STEPS
    r1=json.loads((folder/'full-train-result.json').read_text());r2=json.loads((folder/'resume-train-result.json').read_text());assert r1==r2
    q1=json.loads((folder/'full-search-result.json').read_text());q2=json.loads((folder/'resume-search-result.json').read_text())
    assert q1['best_id']==q2['best_id'] and digest(semantic(q1))==digest(semantic(q2)) and q1['attempts']==q2['attempts']==Q_STEPS
    assert not (folder/'interrupt-train-result.json').exists() and not (folder/'interrupt-search-result.json').exists()
    # The actual saved corpus is judge-admitted self-made practice, not a held
    # out model-quality evaluation; report exact resumption only.
    receipt={'scope':'real LOOP CPU trainer and bounded quantum search, fresh processes; not model quality or fault tolerance',
             'runtime':{'torch':str(torch.__version__),'transformers':transformers.__version__,'numpy':np.__version__},
             'training':{'model':'default GPT-NeoX from axiom_loop.model.build','verified_practice_tasks':len(practice),'ordered_sequences':len(rows),
                         'data_sha256':a['identity']['data_sha256'],'steps':STEPS,'batch':BATCH,'hard_kill_after_steps':12,
                         'post_resume_steps':STEPS-12,'partial_checkpoint_sha256':train_partial_sha,'sample_chain':a['sample_chain'],
                         'checkpoint_bytes':(folder/'full.ckpt').stat().st_size,'identical_state_fields':fields,
                         'initial_loss':a['losses'][0],'last_loss':a['losses'][-1],'mean_loss':r1['loss'],'model_sha256':r1['model_sha256']},
             'search':{'reference_id':q1['identity']['reference'],'policy':q1['identity']['policy'],'attempts':Q_STEPS,
                       'hard_kill_after_attempts':3,'post_resume_attempts':5,'partial_checkpoint_sha256':search_partial_sha,
                       'semantic_event_sha256':digest(semantic(q1)),'best_id':q1['best_id'],'best_resources':q1['best_resources']},
             'timings':timing}
    checkpoint_io.atomic_bytes(folder/'receipt.json',C.canonical(receipt));print(json.dumps(receipt,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--worker',nargs=2)
    a=p.parse_args();worker(*a.worker,a.folder) if a.worker else main(a.folder)
