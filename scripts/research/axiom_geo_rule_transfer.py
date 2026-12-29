"""Train rule atlas on a disjoint panel and evaluate unseen coordinate charts."""
import argparse,json,time,random
from pathlib import Path
from axiom_loop.geometry.charts import anf_baseline,verify
from axiom_loop.geometry.rules import learn,apply_policy
from axiom_loop.geometry.transfer import RuleAtlas
from axiom_geo_benchmark import panel
def main(o):
    train=panel(530110,8);test=panel(530621,24)
    tr={tuple(t)for n,t,_ in train};test=[(n,t,ref)for n,t,ref in test if tuple(t)not in tr]
    budget=dict(beam=8,max_gates=4,max_dimension=9,products_cap=150000)
    p=learn([(n,t)for n,t,ref in train],**budget)[0]
    atlas=RuleAtlas();start=time.monotonic()
    for n,t,_ in train:
        c,m=apply_policy(n,t,p,**budget);atlas.add(c,t)
    training_s=time.monotonic()-start
    rows=[]
    for n,t,ref in test:
        base=anf_baseline(n,t);fixed,m=apply_policy(n,t,p,**budget);c=atlas.lookup(n,t)
        hit=c is not None
        if not hit or c.and_count>fixed.and_count:c=fixed
        assert verify(c,t)
        rows.append(dict(target=t,baseline=base.and_count,hidden=ref.and_count,fixed=fixed.and_count,transferred=c.and_count,atlas_hit=hit,certificate=c.to_dict(),hidden_certificate=ref.to_dict(),fixed_certificate=fixed.to_dict()))
    rng=random.Random(530622);negative=[]
    for _ in range(12):
        t=[rng.randrange(1<<16)for j in range(3)];c=atlas.lookup(4,t)
        if c:assert verify(c,t)
        negative.append(dict(target=t,matched=c is not None))
    result=dict(train_seed=530110,test_seed=530621,training_rules=len(atlas.rules),orbit_transforms=atlas.transforms,distinct_indexed_charts=len(atlas.index),training_seconds=training_s,heldout_cases=len(rows),
        matches=sum(x['atlas_hit']for x in rows),baseline=sum(x['baseline']for x in rows),hidden=sum(x['hidden']for x in rows),fixed=sum(x['fixed']for x in rows),transferred=sum(x['transferred']for x in rows),
        hidden_wins=sum(x['transferred']<x['hidden']for x in rows),hidden_ties=sum(x['transferred']==x['hidden']for x in rows),hidden_losses=sum(x['transferred']>x['hidden']for x in rows),out_of_family_hits=sum(x['matched']for x in negative),rows=rows,unstructured=negative)
    result['atlas']=atlas.to_dict()
    Path(o.output).write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k not in ('rows','unstructured','atlas')})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');main(p.parse_args())
