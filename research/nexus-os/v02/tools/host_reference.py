"""Independent host harness for native ABI and exact V4 distribution comparisons."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from decimal import Decimal,localcontext
from axiom_loop.nexusq.language import compile_source,Program
from axiom_loop.nexusq.runtime import _apedp_gates
from axiom_gtc.exact_frame_simulator import Cyclo
from apedp_dyn.nexus_qwp_r14 import exact_basis_probabilities
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
OPS=['H','X','Y','Z','S','SDG','T','TDG','CX','CZ','SWAP','CCX','CCZ']
class Gate(C.Structure):_fields_=[('op',C.c_uint8),('a',C.c_uint8),('b',C.c_uint8),('c',C.c_uint8)]
class Prob(C.Structure):_fields_=[('a',C.c_int64),('b',C.c_int64)]
class Job(C.Structure):
    _fields_=[(s,C.c_uint32) for s in ('abi','kind','width','ngates','exp','outcomes','status','pad')]+[(s,C.c_uint64) for s in ('target','done','seed','rng','hash','cookie')]+[('gates',Gate*64),('probs',Prob*32),('counts',C.c_uint64*32)]

def to_job(p,kind,shots,seed):
    j=Job(2,kind,p.width,len(p.gates),0,0,0,0,shots,0,seed,seed,14695981039346656037,0)
    for i,g in enumerate(p.gates):j.gates[i]=Gate(OPS.index(g[0])+1,*g[1:])
    return j

def expected(j):
    with localcontext() as ctx:
        ctx.prec=100;root=Decimal(2).sqrt();cut=[];a=b=0
        for i in range(j.outcomes):
            a+=j.probs[i].a;b+=j.probs[i].b;cut.append(int((Decimal(a)+Decimal(b)*root)*2**32/2**j.exp))
    counts=[0]*j.outcomes;x=j.seed;h=14695981039346656037;mask=(1<<64)-1
    for _ in range(j.target):
        x^=x>>12;x^=(x<<25)&mask;x^=x>>27;x&=mask
        u=((x*2685821657736338717)&mask)>>32
        out=next(i for i,t in enumerate(cut) if u<t);counts[out]+=1;word=((1<<j.width)-1 if out else 0) if j.kind else out;h=((h^word)*1099511628211)&mask
    return counts,h

def harness(output):
    with tempfile.TemporaryDirectory() as td:
        lib=Path(td)/'user.so';subprocess.run(['gcc','-O2','-Wall','-Wextra','-Werror','-std=c17','-DNX_HOST','-fPIC','-shared',str(ROOT/'kernel/user.c'),'-o',str(lib)],check=True)
        step=C.CDLL(str(lib)).nx_step;step.argtypes=[C.POINTER(Job)];step.restype=C.c_int
        examples=[]
        for stem,kind,shots,seed in [('stream_10m',1,250000,42),('entangle',0,8192,7),('phase',0,8192,19)]:
            p=compile_source((ROOT/'examples'/f'{stem}.nq').read_text());j=to_job(p,kind,shots,seed)
            while j.done<j.target:assert step(C.byref(j))==1
            counts,h=expected(j);assert counts==list(j.counts)[:j.outcomes] and h==j.hash
            if kind:
                from axiom_loop.vqc.hybrid import exact_expectation
                assert exact_expectation(p.width,p.gates,'Z'+'I'*(p.width-1))==Cyclo((0,1,0,-1),1)
                assert j.exp==2 and [(x.a,x.b) for x in j.probs][:2]==[(2,1),(2,-1)]
            else:
                ref=exact_basis_probabilities(p.width,_apedp_gates(p.gates));assert len(ref)==j.outcomes
                for i,(a,e) in enumerate(ref):
                    q=j.probs[i];assert Cyclo((q.a,q.b,0,-q.b),j.exp)==Cyclo(a,e),(stem,i,q.a,q.b,j.exp,a,e)
            examples.append({'name':stem,'program_sha256':p.digest,'shots':j.done,'slots':j.done*j.width,'counts':counts,'fnv64':j.hash,'probability_exponent':j.exp,'probability_pairs':[[q.a,q.b] for q in list(j.probs)[:j.outcomes]],'independent_sample_parity':True,'exact_distribution_reference':'V4 expectation' if kind else 'APEDP basis probabilities'})
        # Randomized circuits check the native integer distribution on all 32 outcomes.
        cases=0;outcomes=0;seed=13;rng=np.random.default_rng(seed)
        for i in range(100):
            width=i%4+2;gs=[]
            for k in range(15):
                name=OPS[int(rng.integers(0,len(OPS) if width>=3 else len(OPS)-2))];n=3 if name.startswith('CC') else 2 if name.startswith('C') or name=='SWAP' else 1
                gs.append((name,*map(int,rng.choice(width,n,replace=False))))
            p=Program('random_native',width,tuple(gs),None);j=to_job(p,0,32,i+1);assert step(C.byref(j))==1
            ref=exact_basis_probabilities(width,_apedp_gates(gs))
            for q,(a,e) in zip(list(j.probs)[:j.outcomes],ref):assert Cyclo((q.a,q.b,0,-q.b),j.exp)==Cyclo(a,e),(i,gs,q.a,q.b,j.exp,a,e)
            cases+=1;outcomes+=len(ref)
        p=compile_source((ROOT/'examples/entangle.nq').read_text());j=to_job(p,0,1,1);j.gates[1].b=0;assert step(C.byref(j))==0
        j=to_job(p,0,1,1);j.target=25000001;assert step(C.byref(j))==0
        j=to_job(p,0,1,1);j.counts[0]=1;assert step(C.byref(j))==0
        receipt={'native_abi':2,'examples':examples,'random_circuits':cases,'independent_exact_outcomes':outcomes,'rejected_malformed_cases':3,'physical_qpu':False,'native_scope':'bounded mathematical subset, not full V4'};output.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    import sys;harness(Path(sys.argv[1]))
