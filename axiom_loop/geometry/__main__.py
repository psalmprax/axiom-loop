"""JSON file CLI: python -m axiom_loop.geometry INPUT OUTPUT [--verify]."""
import argparse,json
from fractions import Fraction
from pathlib import Path
from .engine import GeometryEngine,verify_receipt

def run(problem):
    e=GeometryEngine();k=problem['kind']
    if k=='boolean':return e.boolean(problem['input_bits'],problem['target'],**problem.get('budget',{}))
    if k=='field_tensor':return e.field_tensor(problem['table'],limit=problem.get('limit',4096))
    if k=='paired_tensor':return e.paired_tensor(problem['table'],problem['full_rank_masks'])
    if k=='atlas':return e.train_atlas(problem['panel'],**problem.get('budget',{}))
    if k=='invariant':return e.invariant(problem['transformations'],field=problem.get('field','Q'),max_trials=problem.get('max_trials',10000))
    if k=='signed_permutation':return e.signed_permutation(problem['input_bits'],problem['permutation'],problem['phase'],problem['old_cost'])
    raise ValueError('kind')
def encode(x):
    if isinstance(x,Fraction):return str(x)
    raise TypeError(type(x).__name__)
def main():
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('--verify',action='store_true');a=p.parse_args()
    problem=json.loads(Path(a.input).read_text())
    if a.verify:
        if not verify_receipt(problem,json.loads(Path(a.output).read_text())):raise SystemExit('certificate refused')
        print('independently verified');return
    result=run(problem)
    if result.get('verified') and not verify_receipt(problem,result):raise SystemExit('certificate refused')
    Path(a.output).write_text(json.dumps(result,default=encode,indent=2)+'\n')
    print(result['kind'],result.get('improved',result.get('candidates')),result.get('verified'))
if __name__=='__main__':main()
