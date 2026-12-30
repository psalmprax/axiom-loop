"""Memory-safe checkpoint adapter for the user's unmodified Google DQI verifier.

The original verifier supplies canonical hashing, register validation, field
tables, RNG tasks, simulator, phase/restoration checks and per-shot counts.
The official wrapper's reaction-depth report exceeds this environment's
memory; stop after the original batch function returns and compute the same
score formula with its own confidence/repetition routines. Never label this
a completed unmodified CLI run or an official leaderboard result.
"""
import argparse,hashlib,json,sys,time,concurrent.futures,multiprocessing as mp
from pathlib import Path
from collections import Counter

def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
class BatchesComplete(Exception):pass

def main():
    p=argparse.ArgumentParser()
    p.add_argument("official_root");p.add_argument("candidate");p.add_argument("checkpoint");p.add_argument("receipt")
    p.add_argument("--salt",default="");p.add_argument("--shots",type=int,default=102400);p.add_argument("--batch",type=int,default=2048);p.add_argument("--workers",type=int,default=1)
    a=p.parse_args();root=Path(a.official_root).resolve()
    sys.path.insert(0,str(root/"kickmix"));sys.path.insert(0,str(root/"verifiers/dqi"))
    import kickmix as km
    import verify_submission_dqi as v
    candidates=Path(a.candidate);checkpoint=Path(a.checkpoint)
    identity={"candidate_sha256":sha(candidates),"verifier_sha256":sha(v.__file__),"kickmix_sha256":sha(km.__file__),"seed":39004537,"salt":a.salt,"shots":a.shots,"batch":a.batch,"log2_delta":-128}
    if a.shots<=0 or a.batch<=0 or a.shots%a.batch or a.workers<1:raise ValueError("shot count")
    if checkpoint.exists():
        record=json.loads(checkpoint.read_text())
        if record["identity"]!=identity:raise ValueError("checkpoint identity mismatch")
    else:record={"identity":identity,"completed":[]}
    original_hash=v._circuit_sha256
    def checked_hash(c):
        h=original_hash(c)
        if h!=identity["candidate_sha256"]:raise ValueError("canonical circuit bytes differ")
        return h
    v._circuit_sha256=checked_hash
    circuit=km.Circuit.from_file(str(candidates));static=circuit.operation_statistics().num_toffoli_like
    def run(fn,tasks,workers):
        done=record["completed"]
        if len(done)>len(tasks):raise ValueError("checkpoint count")
        for i,row in enumerate(done):
            if row["task"]!=list(tasks[i]):raise ValueError("checkpoint task mismatch")
        def save(i,result):
            done.append({"task":list(tasks[i]),"result":result})
            tmp=checkpoint.with_suffix(".tmp");tmp.write_text(json.dumps(record));tmp.replace(checkpoint)
            print(f"batch {i+1}/{len(tasks)} errors={result[0]}/{result[1]}",file=sys.stderr,flush=True)
        start=len(done)
        if a.workers==1 or "fork" not in mp.get_all_start_methods():
            for i in range(start,len(tasks)):save(i,fn(tasks[i]))
        else:
            # Same official fork worker entry point, tasks and result order.
            v._WORKER_FN=fn
            try:
                with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context("fork")) as pool:
                    for i,result in enumerate(pool.map(v._call_worker,tasks[start:]),start):save(i,result)
            finally:v._WORKER_FN=None
        raise BatchesComplete
    v._run_parallel=run
    spec=v.ProblemSpecDQI(m=4095,n=70,degree=12,r=2016,num_shots=a.shots)
    try:v.verify(circuit,spec,seed=39004537,salt=a.salt,batch_size=a.batch,max_workers=1)
    except BatchesComplete:pass
    else:raise ValueError("unexpected verifier control path")
    results=[row["result"] for row in record["completed"]]
    if len(results)*a.batch!=a.shots:raise ValueError("incomplete")
    value=sum(r[0] for r in results);phase=sum(r[1] for r in results);counts=Counter()
    for r in results:counts.update(r[3])
    eps=v.clopper_pearson_upper_bound(value+phase,a.shots,log2_delta=-128)
    mean=sum(r[2] for r in results)/a.shots
    ok=eps<1/16
    receipt={"schema":"axiom.dqi.receipt/v1","scope_version":"simulator_core","status":"PASS_OFFICIAL_CORE" if ok else "FAIL_OFFICIAL_CORE",**identity,
             "verified_shots":a.shots,"value_errors":value,"phase_errors":phase,
             "effective_error_rate":eps,"toffoli_count":mean,"static_toffoli_like":static,
             "qubits":circuit.num_qubits,"num_ops":len(circuit),"shot_operation_counts":dict(counts),
             "score":v.repetition_overhead(eps)*circuit.num_qubits**2*mean if ok else None,
             "reaction_depth":None,"official_cli_completed":False,"leaderboard_verified":False}
    Path(a.receipt).write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt),flush=True)
    if not ok:sys.exit(1)
if __name__=="__main__":main()
