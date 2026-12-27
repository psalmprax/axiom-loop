"""Small bounded JSON interface and optional all-resource guard."""
import argparse,json
from pathlib import Path
from flat_phase import optimize
from phase_portfolio import METRICS

def run(spec):
    args=dict(spec);n=args.pop('n');guard=args.pop('guard_all',False);inc=args.get('incumbent')
    if guard and inc is None:raise ValueError('guard_all requires explicit incumbent gate circuit')
    q=optimize(n,**args)
    if guard:
        from constants_phase import cost
        actual_incumbent_cost=cost(n,inc['gates'])
    if guard and any(q['cost'][k]>actual_incumbent_cost[k] for k in METRICS):
        # Re-run with zero search steps is not a guaranteed guard; instead
        # validate the supplied exact incumbent and return its actual gates.
        from constants_phase import cost
        from scientia_x.quantum_phase_synthesis import _monomials
        from flat_phase import _cert,_add
        t=args.get('table');off=inc['global_phase'];g=tuple(map(tuple,inc['gates']))
        if t is not None:p=_monomials(n,t);p.pop(0,None)
        else:
            p={}
            for m,c in args['monomials']:_add(p,m,c)
        cert=_cert(n,p,g,off,t)
        return {'method':'R11_resource_guard','gates':g,'global_phase':off,'cost':cost(n,g),'certificate':cert,
                'rejected_native_candidate_cost':q['cost'],'guard_all':True}
    return q
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    out=json.dumps(run(json.loads(a.input.read_text())),separators=(',',':'))+'\n'
    if a.output:a.output.write_text(out)
    else:print(out,end='')
