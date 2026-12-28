"""Train or resume the native blind bridge weights without exporting partial state."""
import argparse
import json
from pathlib import Path

from ..checkpoint_io import atomic_bytes
from ..training_checkpoint import TrainingInterrupted
from .guided_blind import train_guided_weights


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--seed",type=int,default=40401)
    parser.add_argument("--trajectories",type=int,default=2400)
    parser.add_argument("--depth",type=int,default=25)
    parser.add_argument("--steps",type=int,default=160)
    parser.add_argument("--checkpoint-every",type=int,default=10)
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--stop-after",type=int)
    args=parser.parse_args()
    if args.checkpoint.resolve()==args.output.resolve() or args.output.exists():
        parser.error("output must be a new file distinct from checkpoint")
    try:
        weights=train_guided_weights(args.seed,args.trajectories,args.depth,args.steps,
                                     checkpoint=args.checkpoint,resume=args.resume,
                                     checkpoint_every=args.checkpoint_every,stop_after=args.stop_after)
    except TrainingInterrupted as exc:
        print(str(exc))
        return 75
    atomic_bytes(args.output,json.dumps(weights,allow_nan=False).encode())
    return 0


if __name__=="__main__":
    raise SystemExit(main())
