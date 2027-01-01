"""Measure compiled language against direct V4 execution with identical seed/batching."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import time
import numpy as np
from axiom_loop.nexusq import compile_source,execute
from axiom_loop.vqc.hybrid import compile_hybrid

HERE=Path(__file__).parent

def benchmark(name):
    p=compile_source((HERE/'examples'/name).read_text());seed=42;batch=250000
    start=time.perf_counter();result=execute(p,seed=seed,batch=batch);wall=time.perf_counter()-start
    start=time.perf_counter();plan=compile_hybrid(p.width,p.gates);compiled=time.perf_counter();digest=hashlib.sha256();shots=0;bad=0;ones=0
    for words in plan.stream(p.copies,np.random.default_rng(seed),batch=batch):
        digest.update(np.asarray(words,dtype='<u8').tobytes());shots+=len(words)
        ones+=int(np.sum(words==(1<<p.width)-1));bad+=int(np.sum((words!=0)&(words!=(1<<p.width)-1)))
    end=time.perf_counter()
    if digest.hexdigest()!=result['output_sha256_le_u64'] or bad or shots!=result['shots'] or result['counts']!={'0':shots-ones,str((1<<p.width)-1):ones}:raise ArithmeticError('V4 comparison failed')
    return {'example':name,'language_receipt':result,'language_total_wall_seconds':wall,'direct_v4_compile_seconds':compiled-start,'direct_v4_stream_seconds':end-compiled,'direct_v4_output_sha256':digest.hexdigest(),'direct_stream_parity':True,'ghz_invalid_words':bad,'all_one_words':ones,'process_peak_rss_kib_linux':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'scope':'CPU independent width-40 preparations, no cross-shot entanglement; timings include different accounting work'}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--billion',action='store_true');parser.add_argument('--output',type=Path);args=parser.parse_args()
    results=[benchmark('stream_10m.nq')]
    if args.billion:results.append(benchmark('stream_1b.nq'))
    text=json.dumps({'schema':'nexus-q-benchmark/1','results':results},indent=2)+'\n'
    if args.output:args.output.write_text(text)
    else:print(text)
