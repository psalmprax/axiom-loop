"""Create a new benchmark lineage; never impersonate historical weights."""
import argparse
import json
from pathlib import Path
from axiom_loop import model, vocab
from axiom_loop.domains import nnps

def main():
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("--steps",type=int,default=300)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    def pool(seed,n):
        return {str(i):dict(prompt=nnps.prompt_text(t),answer=nnps.to_answer((*t["hidden"]["prog"],nnps.END)))
                for i,t in enumerate(nnps.make_tasks(seed,n))}
    # Reserve evaluation sequences before selecting training rows.
    def key(e):
        return tuple(vocab.sequence("nnps",e["prompt"],e["answer"]))
    unique={}
    for seed in range(61002,61042):
        for e in pool(seed,1024).values():
            unique.setdefault(key(e),e)
        if len(unique)>=1200:
            break
    if len(unique)<600:
        raise ValueError(f"only {len(unique)} unique evaluation candidates")
    evaluation={str(i):e for i,e in enumerate(list(unique.values())[:600])}
    held={key(e) for e in evaluation.values()}
    rows=[]
    for seed in range(61100,61140):
        rows.extend(list(key(e)) for e in pool(seed,1024).values() if key(e) not in held)
        if len(rows)>=2048:
            break
    if len(rows)<2048:
        raise ValueError(f"only {len(rows)} disjoint training rows")
    rows=rows[:2048]
    assert not held.intersection(map(tuple,rows))
    assert len(held)==600
    net,loss=model.train(model.build(61003),rows,steps=a.steps,batch=32,seed=61004,threads=1)
    model.save(net,a.out/"models"/"fresh")
    (a.out/"pool.json").write_text(json.dumps({"nnps":evaluation,"mag":{}}))
    (a.out/"provenance.json").write_text(json.dumps(dict(training_seed_range=[61100,61139],evaluation_seed_range=[61002,61041],model_seed=61003,optimizer_seed=61004,steps=a.steps,training_rows=len(rows),evaluation_rows=len(evaluation),loss=loss),indent=2))
if __name__=="__main__":main()
