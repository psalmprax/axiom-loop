import io
from hashlib import sha256
import random
import struct

import numpy as np
import pytest
import torch

from axiom_loop import checkpoint_io, model, training_checkpoint as C, vocab

CFG=dict(hidden_size=32,num_hidden_layers=1,intermediate_size=64,hidden_dropout=.2,attention_dropout=.2)
ROWS=[vocab.sequence('nnps',str(i),[vocab.NNPS_IDS[i]]) for i in range(12)]
ARGS=dict(steps=8,batch=4,lr=.002,seed=19,threads=1,checkpoint_every=2)


def same(a,b):
    if isinstance(a,torch.Tensor):return isinstance(b,torch.Tensor) and torch.equal(a,b)
    if type(a)!=type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(same(v,b[k]) for k,v in a.items())
    if isinstance(a,(list,tuple)):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def start(seed=7):
    # Lazy Transformers imports can consume global RNG on the first invocation.
    from transformers import GPTNeoXConfig, GPTNeoXForCausalLM  # noqa: F401
    random.seed(212);np.random.seed(123)
    return model.build(seed,**CFG)


def pause(p):
    with pytest.raises(C.TrainingInterrupted) as e:
        model.train(start(),ROWS,checkpoint=p,stop_after=3,**ARGS)
    assert e.value.step==3 and C.read(p)['step']==3


def reseal(path, data):
    buf=io.BytesIO();torch.save(data,buf);raw=buf.getvalue()
    path.write_bytes(C.MAGIC+struct.pack('<Q',len(raw))+sha256(raw).digest()+raw)


def test_exact_resume_with_dropout_and_rng(tmp_path):
    full=tmp_path/'full.ckpt';part=tmp_path/'part.ckpt'
    want,loss=model.train(start(),ROWS,checkpoint=full,**ARGS)
    pause(part)
    random.seed(999);np.random.seed(888)
    got,replayed=model.train(model.build(7,**CFG),ROWS,checkpoint=part,resume=True,**ARGS)
    assert loss==replayed and C.tensor_digest(want.state_dict())==C.tensor_digest(got.state_dict())
    a,b=C.read(full),C.read(part)
    assert same(a,b)
    assert a['rows']==ROWS and a['step']==8 and a['sampler_rng']==C.sampler_at(a['identity'],8)[0]
    before=part.read_bytes();again,replayed_again=model.train(start(),ROWS,checkpoint=part,resume=True,**ARGS)
    assert loss==replayed_again and C.tensor_digest(again.state_dict())==C.tensor_digest(got.state_dict()) and before==part.read_bytes()


def test_mismatched_training_identity_and_explicit_resume(tmp_path):
    p=tmp_path/'run.ckpt';pause(p);before=p.read_bytes()
    for mdl,rows,arg in ((start(8),ROWS,ARGS),(start(),ROWS[::-1],ARGS),
                         (start(),ROWS,ARGS|{'steps':9}),(start(),ROWS,ARGS|{'batch':5}),
                         (start(),ROWS,ARGS|{'lr':.003}),(start(),ROWS,ARGS|{'seed':20})):
        with pytest.raises(ValueError,match='identity'):
            model.train(mdl,rows,checkpoint=p,resume=True,**arg)
    with pytest.raises(ValueError,match='exists'):model.train(start(),ROWS,checkpoint=p,**ARGS)
    with pytest.raises(ValueError,match='no training'):model.train(start(),ROWS,checkpoint=tmp_path/'missing',resume=True,**ARGS)
    assert p.read_bytes()==before


def test_corruption_and_resealed_semantic_cursor_controls(tmp_path):
    p=tmp_path/'run.ckpt';pause(p);raw=p.read_bytes()
    for corrupted in (raw[:-31],raw[:-1]+bytes([raw[-1]^128])):
        p.write_bytes(corrupted)
        with pytest.raises(ValueError,match='length|checksum'):model.train(start(),ROWS,checkpoint=p,resume=True,**ARGS)
    for edit,match in ((lambda s:s.update(sample_chain='f'*64),'sample order'),
                       (lambda s:s['rows'].reverse(),'ordered data'),
                       (lambda s:s['scheduler'].update(last_epoch=9),'scheduler cursor'),
                       (lambda s:s.update(step=2),'cursor'),
                       (lambda s:next(iter(s['optimizer']['state'].values()))['step'].fill_(1),'optimizer cursor'),
                       (lambda s:s['optimizer']['param_groups'][0].update(lr=.99),'optimizer schedule'),
                       (lambda s:s['model'].update({next(iter(s['model'])):next(iter(s['model'].values())).double()}),'model tensor')):
        p.write_bytes(raw);s=C.read(p);edit(s);reseal(p,s)
        with pytest.raises(ValueError,match=match):model.train(start(),ROWS,checkpoint=p,resume=True,**ARGS)


def test_atomic_replace_failure_preserves_previous_checkpoint(tmp_path,monkeypatch):
    p=tmp_path/'old.ckpt';checkpoint_io.atomic_bytes(p,b'old complete')
    def fail(*args):raise OSError('injected rename failure')
    monkeypatch.setattr(checkpoint_io.os,'replace',fail)
    with pytest.raises(OSError,match='rename failure'):checkpoint_io.atomic_bytes(p,b'incomplete successor')
    assert p.read_bytes()==b'old complete' and list(tmp_path.iterdir())==[p]
