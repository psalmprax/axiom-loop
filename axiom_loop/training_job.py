"""Resume the actual shared trainer independently of an unfinished RSI gate.

Use a new checkpoint/output path for an initial run. To resume, provide the
original base model (directory), or its deterministic build seed and complete
config overrides. On resume the exact ordered rows may be recovered from the
sealed checkpoint; any supplied rows must match it. Do not treat this command
as continuation or promotion of a partially evaluated RSI generation.
"""
import argparse
import json
from pathlib import Path

from . import model, training_checkpoint as C


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint',type=Path,required=True)
    p.add_argument('--rows',type=Path)
    parent=p.add_mutually_exclusive_group(required=True)
    parent.add_argument('--parent',type=Path)
    parent.add_argument('--build-seed',type=int)
    p.add_argument('--config',type=Path,help='JSON overrides for reproducible model.build')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--steps',type=int,required=True);p.add_argument('--batch',type=int,default=64)
    p.add_argument('--lr',type=float,default=1e-3);p.add_argument('--seed',type=int,default=0)
    p.add_argument('--threads',type=int,default=2);p.add_argument('--checkpoint-every',type=int,default=10)
    p.add_argument('--resume',action='store_true');p.add_argument('--stop-after',type=int)
    a=p.parse_args()
    if a.output.exists():p.error('output must be a new directory')
    if a.rows is None and not a.resume:p.error('initial training requires ordered rows JSON')
    if a.parent and a.config:p.error('--config applies only to --build-seed')
    rows=json.loads(a.rows.read_text()) if a.rows else C.read(a.checkpoint)['rows']
    base=model.load(a.parent) if a.parent else model.build(a.build_seed,**(json.loads(a.config.read_text()) if a.config else {}))
    try:
        trained,loss=model.train(base,rows,steps=a.steps,batch=a.batch,lr=a.lr,seed=a.seed,threads=a.threads,
                                 checkpoint=a.checkpoint,resume=a.resume,checkpoint_every=a.checkpoint_every,stop_after=a.stop_after)
    except C.TrainingInterrupted as e:
        print(json.dumps({'status':'PAUSED','committed_step':e.step}),flush=True)
        return
    model.save(trained,a.output)
    print(json.dumps({'status':'COMPLETE_TRAINING_ONLY','steps':a.steps,'loss':loss,
                      'model_sha256':C.tensor_digest(trained.state_dict())}),flush=True)


if __name__=='__main__':main()
