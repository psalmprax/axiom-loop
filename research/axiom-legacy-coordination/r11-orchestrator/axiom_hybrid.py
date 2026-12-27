"""One typed dispatch entry point for the verified R11 compiler portfolio.
Every job has explicit semantics. Cross-domain results are never treated as equivalent.
"""
import argparse,json,os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]

def paths(*dirs):
    for d in reversed(dirs):sys.path.insert(0,str(HERE/d))

def run_one(d):
    kind=d['kind'];x=d['input']
    if kind=='hamiltonian':
        paths('axiom-ir-gtc/src');from axiom_gtc.hybrid_hamiltonian_cli import run
        r=run(x)
    elif kind=='phase':
        paths('r11-phase-portfolio','r11-phase-portfolio/deps')
        if 'gates' in x:
            from source_optimizer import optimize_source
            r=optimize_source(**x)
        else:
            from phase_portfolio import compile_phase
            r=compile_phase(**x)
    elif kind=='reversible':
        paths('r11-parity-portfolio','r11-pinned-loop-apedp','axiom-loop-r7','apedp-r7')
        from parity_portfolio import compile_portfolio
        r=compile_portfolio(x['n'],x['circuit'],x.get('incumbent'))
    elif kind=='photonic-fourier':
        paths('r11-photon-hybrid');from compiler import compile_plan
        inp=x['inputs'];queries=x['queries']
        if not 2<=len(inp)<=128 or not 1<=len(queries)<=4096 or sum(inp)>16 or any(type(i)!=int or i<0 for i in inp):raise ValueError('optical budget/input')
        plan=compile_plan({'domain':'fourier','inputs':inp},len(queries));r={'stats':None,'coefficients':[list(plan.coefficient(q)) for q in queries],'denominator':plan.denominator,'semantic':'cyclotomic creation-polynomial coefficients; exact Fourier normalization separate'};r['stats']=plan.stats()
    elif kind=='logical-phase':
        paths('r11-logical-parity');from compile_verify import code,parse_mitm,xorrows,gadget,group_plan,proof
        terms=[tuple(t) for t in x['terms']];s,_,lx,lz=code();maps,_=parse_mitm()
        if not 1<=len(terms)<=78 or any(type(m)!=int or m not in maps or type(a)!=int or not 1<=a<=7 for m,a in terms):raise ValueError('only certified 64/12 single/pair logical Z labels admitted')
        old=gadget([(xorrows(m,lz),a) for m,a in terms]);mins=[(maps[m]['mask'],a) for m,a in terms];ind=gadget(mins);shared=group_plan(mins)
        arms={'original':old,'minimum-independent':ind,'minimum-shared':shared};verified={k:proof(g,s,lx)==sorted(terms) for k,g in arms.items()}
        if not all(verified.values()):raise RuntimeError('logical proof mismatch')
        counts={k:sum(g[0]=='CX' for g in c) for k,c in arms.items()};route=x.get('route','minimum-cx');route=min(counts,key=counts.get) if route=='minimum-cx' else route
        if route not in arms:raise ValueError('logical route');
        r={'route':route,'cnot_counts':counts,'gates':arms[route],'certificate':verified,'scope':'ideal diagonal logical phases on frozen 64/12 CSS; no general fault tolerance'}
    elif kind=='frozen-hybrid-model':
        paths('axiom-ir-gtc/src');from axiom_gtc.frozen_hybrid_inference import FrozenCausalModel,select_frozen_model
        # Only known local frozen checkpoints by relative names; arbitrary path is not a request field.
        folder=x['checkpoint'];allowed={'qtransformer-checkpoints','qtransformer-native','qtransformer-sparse','qtransformer-sparse-second'}
        if folder not in allowed:raise ValueError('known checkpoint required')
        path=next((HERE/'axiom-ir-gtc/benchmarks/data'/folder).glob('hybrid-matched-*.npz'));tokens=x['tokens'];route=x.get('route','auto')
        if route=='auto':m,cal=select_frozen_model(path,context=len(tokens[0]))
        else:m=FrozenCausalModel(path,route);cal=None
        logits=m(tokens);r={'route':m.route,'calibration':cal,'argmax':logits.argmax(-1).tolist(),'logits':logits.tolist(),'scope':'frozen ideal quantum-readout character transformer, classical CPU execution'}
    else:raise ValueError('unsupported workload kind')
    return {'kind':kind,'result':r}

def batch(d):
    if not isinstance(d,list) or not 1<=len(d)<=32:raise ValueError('job budget')
    results=[]
    for job in d:
        try:
            q=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--one'],input=json.dumps(job),text=True,capture_output=True,timeout=180,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
            result=json.loads(q.stdout)
            if q.returncode:result={'kind':job.get('kind'),'result':result}
        except (subprocess.TimeoutExpired,json.JSONDecodeError):result={'kind':job.get('kind'),'result':{'status':'refused','reason':'worker failed or exceeded time budget'}}
        results.append(result)
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('document',nargs='?');p.add_argument('--one',action='store_true');a=p.parse_args()
    try:
        if a.one:r=run_one(json.load(sys.stdin))
        else:
            with open(a.document) as f:d=json.load(f)
            r=batch(d)
        print(json.dumps(r,indent=2,allow_nan=False));return 0
    except (ValueError,TypeError,KeyError,RuntimeError,OverflowError,OSError) as e:print(json.dumps({'status':'refused','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
