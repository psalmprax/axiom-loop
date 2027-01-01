"""Chronological R14 QPU experiment contract: no network or submission.
Fresh calibration required for a live plan. Provider job identifiers are
submitter declarations, not cryptographic authentication.
"""
from pathlib import Path
import sys,json,time,random,hashlib
import numpy as np
import stim
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"r13"))
from live_contract import freeze as base_freeze,canonical,parsedate
from calibration import load_profile,device
from joint_search import read_binary,convert,signatures
from adaptive_campaign import profiles,ix
from axiom_gtc.qwp_signed_posterior import IncrementalWalsh
from qwp_adaptive_control import RegimeFilter

def sha(v):return hashlib.sha256(v).hexdigest()
def freeze_plan(profile,now,live=False,epochs=8,pilots=256,shots=4096):
    if any(type(x)is not int or x<=0 for x in (epochs,pilots,shots)) or epochs>128 or pilots>8192 or shots>65536:raise ValueError("budget")
    if live:
        from datetime import datetime,timezone
        if abs((datetime.now(timezone.utc)-parsedate(now)).total_seconds())>300:raise ValueError("live freeze timestamp is not current")
    base=base_freeze(profile,now,live=live,blocks=1,shots=1)
    d=load_profile(profile);arms=[];schedule=[];root=HERE.parent/"r13/binaries"
    with device(d):
        for r in base["arms"]:
            if r["name"]=="incumbent-pair":continue
            qc=read_binary(root/r["binary"]);src=stim.Circuit.from_file(str(root/r["source"]));c=convert(qc,src);bank,_,_,_=profiles(c,qc)
            chosen=r["chosen"][:10];signed=[];likelihood=[];state=None
            for cc in bank:
                ll,_,n,o=signatures(cc)
                if o!=1:raise ValueError("observable")
                if state is None:state=IncrementalWalsh(n,ll)
                else:state.replace(ll)
                signed.append(state.transform(1,chosen).astype("<f8").tobytes().hex());likelihood.append(state.transform(0,chosen).astype("<f8").tobytes().hex())
            arms.append(dict(basis=r["basis"],binary=r["binary"],source=r["source"],qpy_sha256=r["qpy_sha256"],compressed_sha256=r["compressed_sha256"],source_sha256=r["source_sha256"],chosen=chosen,signed=signed,likelihood=likelihood))
    if sorted(r["basis"] for r in arms)!=["x","z"]:raise ValueError("basis")
    rng=random.Random(141501)
    for e in range(epochs):
        order=list(range(len(arms)));rng.shuffle(order)
        for k in order:
            for role,n in (("pilot",pilots),("evaluation",shots)):
                schedule.append(dict(index=len(schedule),epoch=e,arm=k,role=role,shots=n))
    return dict(schema="axiom-qpu-r14-v1",backend=base["backend"],calibration_sha256=base["calibration_sha256"],calibration_date=base["calibration_date"],frozen_at=base["frozen_at"],live_target_checked=live,provider_execution="not_submitted",arms=arms,schedule=schedule)
def replay_plan(plan,receipt,allow_test=False):
    if plan["schema"]!="axiom-qpu-r14-v1" or not(plan["live_target_checked"] or allow_test):raise ValueError("test-only or invalid plan")
    if receipt["plan_sha256"]!=sha(canonical(plan)) or receipt["backend"]!=plan["backend"] or receipt["calibration_sha256"]!=plan["calibration_sha256"]:raise ValueError("plan binding")
    if len(receipt["runs"])!=len(plan["schedule"]):raise ValueError("run census")
    filters=[];signs=[];srcs=[]
    for arm in plan["arms"]:
        signs.append(np.stack([np.frombuffer(bytes.fromhex(x),dtype="<f8") for x in arm["signed"]]))
        likes=np.stack([np.frombuffer(bytes.fromhex(x),dtype="<f8") for x in arm["likelihood"]]);filters.append(RegimeFilter(likes))
        root=HERE.parent/"r13/binaries";p=root/arm["source"]
        if sha(p.read_bytes())!=arm["source_sha256"] or sha((root/arm["binary"]).read_bytes())!=arm["compressed_sha256"]:raise ValueError("source binding")
        srcs.append(stim.Circuit.from_file(str(p)))
    jobs=set();pending={};rows=[];prior_time=parsedate(plan["frozen_at"])
    for step,run in zip(plan["schedule"],receipt["runs"]):
        k=step["arm"];arm=plan["arms"][k];src=srcs[k]
        if run["index"]!=step["index"] or run["qpy_sha256"]!=arm["qpy_sha256"] or type(run["job_id"])is not str or not run["job_id"] or run["job_id"] in jobs:raise ValueError("job binding")
        dt=parsedate(run["completed_at"])
        if dt<prior_time:raise ValueError("chronology")
        prior_time=dt;jobs.add(run["job_id"])
        counts=run["counts"]
        if type(counts)is not dict or not counts or any(type(s)is not str or len(s)!=src.num_measurements or set(s)-{"0","1"} or type(v)is not int or v<=0 for s,v in counts.items()) or sum(counts.values())!=step["shots"]:raise ValueError("raw counts")
        raw=np.array([[ch=="1" for ch in reversed(s)] for s in counts],dtype=bool)
        det,obs=src.compile_m2d_converter().convert(measurements=raw,separate_observables=True)
        indexes=ix(det,arm["chosen"]);weights=np.array(list(counts.values()),dtype=np.int64)
        if step["role"]=="pilot":
            if k in pending:raise ValueError("extra pilot")
            posterior=filters[k].update(np.repeat(indexes,weights));pending[k]=(step["epoch"],posterior)
        elif step["role"]=="evaluation":
            if k not in pending or pending[k][0]!=step["epoch"]:raise ValueError("missing prior pilot")
            _,posterior=pending.pop(k);values=signs[k][:,indexes]
            a=np.stack([values[0]<0,values.mean(axis=0)<0,posterior@values<0])
            errors=((a!=obs[:,0])*weights).sum(axis=1).tolist()
            rows.append(dict(basis=arm["basis"],epoch=step["epoch"],shots=step["shots"],failures=dict(zip(("nominal","static_mix","pilot_soft"),errors))))
        else:raise ValueError("role")
    if pending:raise ValueError("unevaluated pilot")
    return dict(scope="synthetic test" if allow_test else "submitter-declared hardware count replay",provider_attestation=False,rows=rows)

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest="command",required=True)
    f=sub.add_parser("freeze");f.add_argument("--profile",required=True,type=Path);f.add_argument("--now",required=True);f.add_argument("--out",required=True,type=Path);f.add_argument("--live",action="store_true");f.add_argument("--epochs",type=int,default=8);f.add_argument("--pilots",type=int,default=256);f.add_argument("--shots",type=int,default=4096)
    r=sub.add_parser("replay");r.add_argument("--plan",required=True,type=Path);r.add_argument("--receipt",required=True,type=Path);r.add_argument("--out",required=True,type=Path);r.add_argument("--allow-test",action="store_true")
    args=parser.parse_args()
    if args.command=="freeze":result=freeze_plan(args.profile,args.now,args.live,args.epochs,args.pilots,args.shots)
    else:result=replay_plan(json.loads(args.plan.read_text()),json.loads(args.receipt.read_text()),args.allow_test)
    args.out.write_bytes(canonical(result)+b"\n")
    print("wrote",args.out,"sha256",sha(canonical(result)))
