"""Bounded proof-producing reversible synthesis embedded in generic Clifford+T circuits."""
from . import reversible_designer as designer,virtual_portfolio as vp


def windows(gates,*,max_local_gates=256):
    out=[];start=None;wires=set()
    for i,g in enumerate(gates):
        support=set(g[1:]);valid=g[0] in designer.ALPHABET
        if start is not None and (not valid or len(wires|support)>8 or i-start>=max_local_gates):
            if i-start>=2:out.append((start,i,tuple(sorted(wires))))
            start=None;wires=set()
        if valid:
            if start is None:start=i
            wires|=support
    if start is not None and len(gates)-start>=2:out.append((start,len(gates),tuple(sorted(wires))))
    return out


def embed(source,splices):
    out=[];at=0
    for s in splices:
        out.extend(source[at:s['start']]);out.extend((op,*(s['wires'][q] for q in w)) for op,*w in s['candidate']);at=s['end']
    out.extend(source[at:]);return out


def metrics(n,g):
    m=designer.metrics(n,g);m['other_gates']=sum(op not in designer.ALPHABET for op,*_ in g);m['weighted_cost']+=m['other_gates'];return m


def compile_circuit(n,gates,*,window_budget=32,candidate_budget=96,max_local_gates=256):
    from apedp_dyn.vqc_batch_verifier import verify_reversible_window_splices
    if any(type(x) is not int for x in (window_budget,candidate_budget,max_local_gates)) or not(1<=window_budget<=128 and 1<=candidate_budget<=512 and 2<=max_local_gates<=512):raise ValueError('compiler budgets')
    g=vp.validate(n,gates);allwindows=windows(g,max_local_gates=max_local_gates)
    # Spend finite synthesis budget on largest weighted reversible source
    # regions; no phaseful gate may be crossed or commuted by this wrapper.
    ranked=sorted(allwindows,key=lambda z:(-designer.metrics(n,g[z[0]:z[1]])['weighted_cost'],z[0]));selected_windows=sorted(ranked[:window_budget]);base=[];chosen=[];receipts=[]
    for a,b,w in selected_windows:
        loc={q:i for i,q in enumerate(w)};local=[(op,*(loc[q] for q in x)) for op,*x in g[a:b]];r=designer.synthesize(len(w),local,candidate_budget=candidate_budget)
        base.append({'start':a,'end':b,'wires':w,'candidate':r['baseline']});chosen.append({'start':a,'end':b,'wires':w,'candidate':r['selected']})
        receipts.append({'start':a,'end':b,'wires':w,'status':r['status'],'degree':r['degree'],'control_rank':r['control_rank'],'baseline_metrics':r['baseline_metrics'],'selected_metrics':r['selected_metrics'],'certificate':r['certificate'],'coordinate_witness':r['coordinate_witness']})
    baseline=embed(g,base);candidate=embed(g,chosen)
    bc=verify_reversible_window_splices(n,g,baseline,base);cc=verify_reversible_window_splices(n,g,candidate,chosen)
    return {'schema':'axiom.reversible-designer-pipeline/v1','status':'EXACT','source':g,'baseline':baseline,'selected':candidate,'source_metrics':metrics(n,g),'baseline_metrics':metrics(n,baseline),'selected_metrics':metrics(n,candidate),'available_windows':len(allwindows),'searched_windows':len(selected_windows),'unchanged_unsearched_windows':len(allwindows)-len(selected_windows),'improved_windows':sum(x['status']=='IMPROVED' for x in receipts),'windows':receipts,'baseline_splices':base,'candidate_splices':chosen,'baseline_certificate':bc,'certificate':cc,'claim':'local full-unitary equivalence composed at unchanged circuit boundaries, no free output permutation, no global optimality'}


def main(argv=None):
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--window-budget',type=int,default=32);p.add_argument('--candidate-budget',type=int,default=96);a=p.parse_args(argv);s=json.loads(a.input.read_text())
    if set(s)!={'n','circuit'}:raise ValueError('input schema')
    r=compile_circuit(s['n'],s['circuit'],window_budget=a.window_budget,candidate_budget=a.candidate_budget);a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(r['status'],r['baseline_metrics'],r['selected_metrics']);return 0

if __name__=='__main__':raise SystemExit(main())
