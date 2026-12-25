import argparse,json
from pathlib import Path
from axiom_loop.research.omega_nonlinear_campaign import RuleBook,compile_stream,graph_proof
from apedp_dyn.omega_nonlinear_certificate import lean_source
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('destination');p.add_argument('--width',type=int,required=True);p.add_argument('--memory',required=True);p.add_argument('--proof-source');p.add_argument('--budget',type=int,default=80000);p.add_argument('--refine-rounds',type=int,default=0);a=p.parse_args()
    b=RuleBook(a.memory);refinement=b.refine(rounds=a.refine_rounds);result=compile_stream(a.source,a.destination,a.width,b,budget=a.budget)
    result['recursive_refinement']=refinement
    result['graphs']=[graph_proof(n) for n in (1,2,3)]
    if a.proof_source:Path(a.proof_source).write_text(lean_source((n,src,dst) for (n,src),dst in sorted(b.rules.items())))
    print(json.dumps(result,sort_keys=True))
