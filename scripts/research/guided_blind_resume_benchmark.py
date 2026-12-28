"""Fresh-process SIGKILL and exact replay of default guided blind trainer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from axiom_loop.investigation import guided_checkpoint as C
from axiom_loop.investigation.guided_blind import train_guided_weights


def worker(mode, folder):
    path=folder/("full.ckpt" if mode=="full" else "interrupted.ckpt")
    if mode=="interrupt":
        real=C.save
        def stop_after_commit(path,ident,step,*groups):
            real(path,ident,step,*groups)
            if step==80:
                os.kill(os.getpid(),signal.SIGSTOP)
        C.save=stop_after_commit
    weights=train_guided_weights(checkpoint=path,resume=mode=="resume",checkpoint_every=20)
    (folder/(mode+"-weights.json")).write_text(json.dumps(weights))


def invoke(mode, folder):
    t=time.monotonic()
    p=subprocess.Popen([sys.executable,__file__,"--worker",mode,str(folder)])
    if mode=="interrupt":
        pid,status=os.waitpid(p.pid,os.WUNTRACED)
        if not os.WIFSTOPPED(status):
            raise RuntimeError(f"worker failed before durable stop: {status}")
        os.kill(p.pid,signal.SIGKILL)
        assert p.wait()==-9
    else:
        assert p.wait()==0
    return time.monotonic()-t


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--worker",choices=["full","interrupt","resume"])
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    folder=args.folder.resolve()
    if args.worker:
        return worker(args.worker,folder)
    folder.mkdir()
    times={m:invoke(m,folder) for m in ("full","interrupt")}
    part=folder/"interrupted.ckpt"
    pm,_=C.load(part)
    assert pm["step"]==80
    partial_sha=hashlib.sha256(part.read_bytes()).hexdigest()
    times["resume"]=invoke("resume",folder)
    am,ag=C.load(folder/"full.ckpt");bm,bg=C.load(part)
    assert am==bm and am["step"]==160
    digests=[C.array_digest(g) for g in ag]
    assert digests==[C.array_digest(g) for g in bg]
    assert (folder/"full-weights.json").read_bytes()==(folder/"resume-weights.json").read_bytes()
    receipt={"status":"exact_same_cpu_runtime","identity":am["identity"],"steps":160,"killed_at":80,
             "checkpoint_bytes":part.stat().st_size,"partial_sha256":partial_sha,"tensor_groups":{
                 "parameters":digests[0],"first_moments":digests[1],"second_moments":digests[2]},
             "all_18_arrays_exact":True,"exported_weights_byte_identical":True,"seconds":times}
    (folder/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in receipt.items() if k!="identity"},indent=2))


if __name__=="__main__":
    main()
