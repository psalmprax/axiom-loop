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
    training=pool(61001,2048)
    evaluation=pool(61002,1024)
    rows=[vocab.sequence("nnps",e["prompt"],e["answer"]) for e in training.values()]
    held={tuple(r) for r in rows}
    evaluation={k:e for k,e in evaluation.items() if tuple(vocab.sequence("nnps",e["prompt"],e["answer"])) not in held}
    if len(evaluation)<600: raise ValueError("insufficient disjoint evaluation sequences")
    net,loss=model.train(model.build(61003),rows,steps=a.steps,batch=32,seed=61004,threads=1)
    model.save(net,a.out/"models"/"fresh")
    (a.out/"pool.json").write_text(json.dumps({"nnps":evaluation,"mag":{}}))
    (a.out/"provenance.json").write_text(json.dumps(dict(training_seed=61001,evaluation_seed=61002,model_seed=61003,optimizer_seed=61004,steps=a.steps,training_rows=len(rows),evaluation_rows=len(evaluation),loss=loss),indent=2))
if __name__=="__main__":main()
