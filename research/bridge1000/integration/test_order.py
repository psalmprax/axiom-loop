from pathlib import Path
from itertools import permutations
import random,json
from optimal_order import optimal_order
from representation_bridge import evaluate
def main():
    rng=random.Random(30125829);rows=[]
    types=['boolean','counting','probability','rational','amplitude','minplus']
    for i in range(36):
        n=4+i%3;names=[f'v{j}' for j in range(n)];dims={v:2+(rng.randrange(2))for v in names}
        kind=types[i%6];fs=[]
        for j in range(n+2):
            scope=sorted(rng.sample(names,1+rng.randrange(3)))
            length=1
            for v in scope:length*=dims[v]
            vals=[]
            for _ in range(length):
                x=rng.randrange(4)
                vals.append(bool(x%2)if kind=='boolean' else x if kind=='counting' else f'{x}/3' if kind=='probability' else x-2 if kind=='rational' else [x-2,rng.randrange(-1,2)] if kind=='amplitude' else x-2)
            fs.append({'scope':scope,'values':vals})
        spec={'semiring':kind,'variables':dims,'factors':fs,'keep':[names[0]],'normalize':False}
        r=optimal_order(spec);orders=list(permutations(names[1:]))
        values=[sum(evaluate(spec,o)['operations'].values())for o in orders]
        assert r['exact_operation_count']==min(values)
        rows.append({'spec':spec,'optimal_order':r['optimal_order'],'cost':r['exact_operation_count'],'prior_portfolio_cost':r['prior_portfolio_operations'],'order_enumerations':len(orders),'saved':r['saved_vs_portfolio'],'certificate':r['certificate']})
    out={'checks':len(rows),'all_minimum_verified':True,'enumerated_orders':sum(r['order_enumerations']for r in rows),'strict_improvements':sum(r['saved']>0 for r in rows),'prior_ops':sum(r['prior_portfolio_cost']for r in rows),'optimized_ops':sum(r['cost']for r in rows),'rows':rows}
    Path(__file__).with_name('optimal-order-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':main()
