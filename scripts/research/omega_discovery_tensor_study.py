"""R10 actual DQI tensor and CPU kernel experiment (not a decoder splice)."""
import argparse
import hashlib
import json
import statistics
import time
from pathlib import Path
import numpy as np
from scientia_x.omega_field_isotopy import discover
from axiom_gtc.omega_actual_tower import recover_terms
from axiom_gtc.omega_tensor_roadmap import refine, packed_bilinear
from axiom_gtc.omega_dataflow_frames import compile_shared
from apedp_dyn.omega_field_isotopy_certificate import verify, verify_terms
from apedp_dyn.omega_trace_certificate import verify_compiled
from axiom_loop.research.omega_roadmap_controller import policy_replay


def digest(x):
    return hashlib.sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()


def dense(T,a,b):
    n=len(T);basis=np.arange(n,dtype=np.uint32)
    l=(a[:,None]>>basis)&1;r=(b[:,None]>>basis)&1
    return np.bitwise_xor.reduce(np.where((l[:,:,None]&r[:,None,:])!=0,T,0),axis=(1,2))


def benchmark(T,terms,seed):
    n=len(T);T=np.asarray(T,np.uint32);rng=np.random.default_rng(seed);rows=[]
    for size in (32,512,2048):
        a,b=rng.integers(0,1<<n,(2,size),dtype=np.uint32)
        expect=dense(T,a,b);assert np.array_equal(expect,packed_bilinear(n,terms,a,b))
        ds=[];ps=[]
        for i in range(9):
            for f,times in ((lambda:dense(T,a,b),ds),(lambda:packed_bilinear(n,terms,a,b),ps))[::(-1 if i%2 else 1)]:
                t=time.perf_counter_ns();actual=f();times.append(time.perf_counter_ns()-t)
                assert np.array_equal(expect,actual)
        rows.append(dict(degree=n,batch=size,dense_ns=statistics.median(ds),packed_ns=statistics.median(ps),
                         speedup=statistics.median(ds)/statistics.median(ps),
                         dense_main_tensor_bytes=size*n*n*4,packed_main_tensor_bytes=size*len(terms)*4,
                         exact_outputs=size, repetitions=9))
    return rows


def run(source,output):
    started=time.monotonic();raw=source.read_bytes();models=json.loads(raw);cache={};rows=[];cpu=[];sizes=set()
    for i,region in enumerate(models):
        T=region['model']['tensor'];n=len(T);h=digest(T)
        if h not in cache:
            c=discover(T);verify(T,c);base=recover_terms(c);verify_terms(T,base)
            search=refine(n,base,steps=12);new=search['terms'];verify_terms(T,new);costs={};allc={}
            for label,terms in [('base',base),('refined',new)]:
                for policy in ('original','greedy'):
                    gates=compile_shared(n,n,terms,policy=policy,seed=4813)
                    cert=verify_compiled(T,[1<<i for i in range(n)],gates)
                    arm=label+'_'+policy;counts=cert['counts'];costs[arm]=counts['CCX']*100000+counts['CX'];allc[arm]=counts
            cache[h]={'content':h,'group':str(n),'basis_pairs':n*n,'original_rank':len(base),'refined_rank':len(new),'original_weight':search['original_cost'][1],'refined_weight':search['cost'][1],'accepted_moves':search['accepted_moves'],'pair_trials':search['pair_trials'],'costs':costs,'counts':allc}
            if n not in sizes:
                cpu.extend(benchmark(T,new,4813+n));sizes.add(n)
        row={**cache[h],'start':region['start'],'end':region['end']};rows.append(row)
        if (i+1)%20==0:print('tensor regions',i+1,'unique',len(cache),flush=True)
    data=list(cache.values());train=[r for r in data if int(r['content'][:8],16)%4!=0];evaluation=[r for r in data if int(r['content'][:8],16)%4==0]
    replay=policy_replay(train,evaluation,1)
    result={'input_sha256':hashlib.sha256(raw).hexdigest(),'scope':'local arbitrary-input bilinear modules, no full decoder splice','rows':rows,'unique_tensors':len(cache),'calibration':replay,'cpu':cpu,'runtime_seconds':time.monotonic()-started}
    output.write_text(json.dumps(result,indent=2)+'\n')
    print('complete',len(rows),len(cache),'cpu',cpu,'replay',replay,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.source,a.output)
