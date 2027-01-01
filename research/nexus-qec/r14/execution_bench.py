"""Exact addressed registers, compiled syndrome parity, structured quantum states."""
from pathlib import Path
import sys,time,json,random,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"r13"))
from joint_search import read_binary,convert,signatures
from receipts import load_joint
from axiom_loop.research.qwp_memory import DeltaMemory
from scientia_x.qwp_linear_processor import compile_rows,columns,run
from apedp_dyn.nexus_qwp_r14 import verify_journal,verify_program,exact_basis_probabilities
from axiom_gtc.qwp_quantum_processor import compile_gates,execute
from axiom_gtc.qwp_signed_posterior import IncrementalWalsh
from fractions import Fraction
import stim

def timed(f):
    t=time.perf_counter();v=f();return v,time.perf_counter()-t
def circuits():
    joint=load_joint();win=next(r["name"] for r in joint["comparisons"] if r["strict_admission"])
    for b in "xz":
        r=next(r for r in joint["final"] if (r["name"],r["basis"])==(win,b))
        base=HERE.parent/"r13/binaries";src=stim.Circuit.from_file(str(base/r["source"]));qc=read_binary(base/r["binary"]);c=convert(qc,src);ll,_,n,o=signatures(c)
        yield b,ll,n
def processor():
    out=[]
    for b,ll,n in circuits():
        # Exactly one column per distinct physical categorical alternative;
        # independent bits represent an abstract parity input, not a simulator
        # of mutually exclusive alternative selection.
        col=[m for loc in ll for m,p in loc];width=len(col)
        rows=[sum(((m>>j)&1)<<i for i,m in enumerate(col)) for j in range(n+1)]
        prog,ct=timed(lambda:compile_rows(width,rows,1024));verify_program(rows,prog)
        cols=columns(rows,width);assert list(cols)==col
        rng=random.Random(14140+(b=="z"));events=[tuple(rng.sample(range(width),rng.randint(1,5))) for _ in range(20000)]
        initial=rng.getrandbits(width)
        def rebuild():
            word=initial;output=[]
            for e in events:
                for i in e:word^=1<<i
                output.append(sum(((r&word).bit_count()%2)<<j for j,r in enumerate(rows)))
            return output
        def incremental():
            syndrome=sum(((r&initial).bit_count()%2)<<j for j,r in enumerate(rows));output=[]
            for e in events:
                for i in e:syndrome^=cols[i]
                output.append(syndrome)
            return output
        full,bt=timed(rebuild);inc,it=timed(incremental);assert full==inc
        for _ in range(32):
            x=rng.getrandbits(width);assert run(prog,x)==sum(((r&x).bit_count()%2)<<j for j,r in enumerate(rows))
        # Change one probability-bearing location at a time; update from known
        # content lease. Compare full rebuild under identical 64 edit sequence.
        w=IncrementalWalsh(n,ll);edits=[i for i,l in enumerate(ll) if l and sum(p for _,p in l)*Fraction(101,100)<Fraction(1,2)][:64]
        cur=list(ll);times=[];new_times=[];max_error=0.;calc=0;rebuilt_calc=0
        for i in edits:
            newer=[(m,p*Fraction(101,100)) for m,p in cur[i]]
            rec,t=timed(lambda:w.patch([(cur[i],newer,1)]));times.append(t);calc+=rec["unique_recomputed"]
            cur[i]=newer;ref,t=timed(lambda:IncrementalWalsh(n,cur));new_times.append(t);rebuilt_calc+=len(ref.cache)
            v=w.transform(1,list(range(10)));z=ref.transform(1,list(range(10)));max_error=max(max_error,float(np.max(abs(v-z))))
        assert max_error<1e-10
        out.append(dict(basis=b,fault_alternatives=width,outputs=n+1,naive_xors=prog["naive"],compiled_xors=len(prog["ops"]),compile_seconds=ct,events=len(events),equal_outputs=True,recompute_seconds=bt,increment_seconds=it,edit_count=len(edits),factor_rebuild_seconds=sum(new_times),factor_patch_seconds=sum(times),factor_recomputed=calc,baseline_recomputed=rebuilt_calc,max_marginal_error=max_error))
        print("processor",out[-1],flush=True)
    return out
def memory():
    rng=random.Random(14149);m=DeltaMemory(1024,256);journal=[];expected=[0]*1024
    for i in range(2048):
        updates=[(j,rng.getrandbits(256)) for j in rng.sample(range(1024),4)]
        journal.append(m.transact(m.head,updates))
        for j,v in updates:expected[j]=v
    assert verify_journal(1024,256,journal,m.head)==expected==m.snapshot()["values"]
    # Preserve journal as digest of deterministic replay corpus, not entire data.
    return dict(registers=1024,width=256,commits=len(journal),writes=8192,head=m.head,verified=True)
def quantum():
    rng=random.Random(14155);rows=[];cases=0;basis_states=0;phase_error=0.
    for i in range(18):
        n=2+i%5;g=[]
        for _ in range(16):
            if rng.random()<.30:g.append((rng.choice(["CX","CZ"]),*rng.sample(range(n),2)))
            else:g.append((rng.choice(["H","T","TDG","S","SDG","X","Z"]),rng.randrange(n)))
        # Deliberate cancelling phase pair and H pair.
        g += [("T",0),("TDG",0),("H",1),("H",1)]
        p=compile_gates(n,g);exact=execute(p);mp=execute(p,"mps",max_bond=64)
        truth=exact_basis_probabilities(n,g);numerical=np.abs(mp.statevector())**2
        # MPS convention q0 most significant; exact frame q0 least significant.
        for j,(coeffs,e) in enumerate(truth):
            z=exact.basis_probability(j)
            if (z.coeffs,z.exp)!=(coeffs,e):raise ValueError("exact phase replay")
            rev=int(f"{j:0{n}b}"[::-1],2);phase_error=max(phase_error,abs(numerical[rev]-complex(z).real))
        assert not mp.discarded_norm_sum>1e-12
        cases+=1;basis_states+=len(truth)
    # structured 256-qubit exact product of 128 independent Bell phases.
    g=[x for i in range(0,256,2) for x in (("H",i),("CX",i,i+1),("T",i))]
    e,sec=timed(lambda:execute(compile_gates(256,g),max_support=8,max_total_support=512))
    # Bell (|00> + exp(iπ/4)|11>)/sqrt2: XX expectation 1/sqrt2.
    for i in range(0,256,2):
        v=e.pauli_expectation((1<<i)|(1<<(i+1)),0)
        if abs(complex(v).real-2**-.5)>1e-12:raise ValueError("Bell phase")
    # 64-qubit numerical MPS GHZ, verify both phase and norm without dense state.
    g=[("H",0)]+[("CX",i,i+1) for i in range(63)]+[("T",0)]
    m,ms=timed(lambda:execute(compile_gates(64,g),"mps",max_bond=4))
    x=np.array([[0,1],[1,0]],complex)
    a=m.expectation_product({i:x for i in range(64)})
    assert abs(a-2**-.5)<1e-10 and abs(m.norm_squared()-1)<1e-10 and m.discarded_norm_sum<1e-10
    return dict(exact_cases=cases,verified_basis_probabilities=basis_states,mps_max_probability_error=float(phase_error),exact_256=dict(metrics=e.metrics(),wall_seconds=sec,verified_bell_pairs=128),mps_64=dict(stored_amplitudes=m.stored_amplitudes,wall_seconds=ms,discarded_norm_sum=m.discarded_norm_sum,xx=float(a.real),norm=m.norm_squared()))
if __name__=="__main__":
    out={}
    for fn in (memory,quantum,processor):
        out[fn.__name__]=fn();(HERE/"evidence/execution.json").write_text(json.dumps(out,indent=2));print(fn.__name__,out[fn.__name__],flush=True)
