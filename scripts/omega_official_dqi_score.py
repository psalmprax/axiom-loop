"""Resumable DQI official-score components without materializing the
unscored reaction-depth diagnostic, which is memory-intensive on 1GB KMBs.

Uses the official verifier's untouched batch task generation, input
distribution, simulator callbacks, error accounting and confidence functions.
The executor checkpoints each batch and stops after all official callbacks,
before reaction_depth. NOT a successful unmodified official CLI run.
"""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
import kickmix as km
from dqi import verify_submission_dqi as official

class BatchesComplete(Exception):pass
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def atomic(p,d):
    t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(d,indent=2)+'\n');t.replace(p)
def main():
    a=argparse.ArgumentParser()
    a.add_argument('circuit',type=Path);a.add_argument('checkpoint',type=Path);a.add_argument('receipt',type=Path)
    a.add_argument('--salt',required=True);a.add_argument('--batch-size',type=int,default=2048)
    a.add_argument('--num-shots',type=int,default=102400);a.add_argument('--seed',type=int)
    args=a.parse_args()
    if args.num_shots<=0 or args.num_shots%args.batch_size:raise ValueError('shot configuration')
    spec=official.ProblemSpecDQI.benchmark_instance(num_shots=args.num_shots)
    identity={'circuit_sha256':sha(args.circuit),'verifier_sha256':sha(official.__file__),'kickmix_sha256':sha(km.__file__),'salt':args.salt,'seed':args.seed,'batch_size':args.batch_size,'num_shots':spec.num_shots,'max_workers':1}
    saved=json.loads(args.checkpoint.read_text()) if args.checkpoint.exists() else {'identity':identity,'completed':[]}
    if saved['identity']!=identity:raise ValueError('checkpoint identity mismatch')
    def execute(fn,tasks,max_workers):
        if max_workers!=1 or len(tasks)*args.batch_size!=spec.num_shots:raise ValueError('batch plan')
        if len(saved['completed'])>len(tasks):raise ValueError('checkpoint length')
        for i,t in enumerate(tasks):
            if i<len(saved['completed']):
                if saved['completed'][i]['task']!=list(t):raise ValueError('checkpoint task mismatch')
                continue
            start=time.monotonic();result=fn(t)
            saved['completed'].append({'task':list(t),'result':result,'batch_seconds':time.monotonic()-start})
            atomic(args.checkpoint,saved)
            print(f'official batch {i+1}/{len(tasks)} errors={sum(x["result"][0]+x["result"][1] for x in saved["completed"])}',flush=True)
        raise BatchesComplete
    old=official._run_parallel;official._run_parallel=execute
    circuit=km.Circuit.from_file(str(args.circuit),format='kmb')
    q=circuit.num_qubits;bits=circuit.num_bits;ops=len(circuit)
    try:official.verify(circuit,spec,seed=args.seed,salt=args.salt,batch_size=args.batch_size,max_workers=1)
    except BatchesComplete:pass
    finally:official._run_parallel=old
    if len(saved['completed'])*args.batch_size!=spec.num_shots:raise ValueError('incomplete evaluation')
    r=[x['result'] for x in saved['completed']]
    v=sum(x[0] for x in r);p=sum(x[1] for x in r);t=sum(x[2] for x in r)/spec.num_shots
    ep=official.clopper_pearson_upper_bound(v+p,spec.num_shots,log2_delta=official.DEFAULT_LOG2_DELTA)
    passed=ep<1/16
    stats={}
    for x in r:
        for k,n in x[3].items():stats[k]=stats.get(k,0)+n
    result=dict(schema="axiom.dqi.receipt/v1",scope_version="score_components",identity=identity,status='PASS_OFFICIAL_SCORE_COMPONENTS' if passed else 'FAIL_OFFICIAL_ERROR_BOUND',score=official.repetition_overhead(ep)*q*q*t if passed else None,verified_shots=spec.num_shots,
                value_errors=v,phase_errors=p,effective_error_rate=ep,empirical_error_rate=(v+p)/spec.num_shots,num_qubits=q,num_bits=bits,num_ops=ops,toffoli_count=t,shot_operation_counts=stats,
                default_shot_budget=spec.num_shots==official.DEFAULT_NUM_SHOTS,unmodified_cli_pass=False,reaction_depth=None,
                scope='Official verifier batch callbacks and exact score formula; serial checkpoint executor; unscored reaction depth not requested; local task score, not leaderboard')
    atomic(args.receipt,result);print(json.dumps(result,indent=2),flush=True)
    if not passed:raise SystemExit(1)
if __name__=='__main__':main()
