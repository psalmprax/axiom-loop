"""Fixed training/held-out geometry selection experiment. Generate targets
without exposing generating rules to the search, checking full truth tables.
Do not claim these deliberately structured fixtures establish universal advantage.
"""
import argparse,json,random,time
from dataclasses import asdict
from pathlib import Path
from axiom_loop.geometry.charts import truth,combine,discover,verify,anf_baseline,Basis,Certificate
from axiom_loop.geometry.rules import learn,apply_policy

def panel(seed,size):
    r=random.Random(seed);out=[]
    for j in range(size):
        n=4;x=truth(n)
        # Scramble input coordinates independently using an invertible linear
        # chart. Only full truth tables and domain size reach the discovery engine.
        rows=x[1:]
        for _ in range(12):
            a,b=r.sample(range(n),2);rows[b]^=rows[a]
        # Exact hidden construction. Search only receives n and target tables.
        B=Basis(x);a,b,c,d=(B.reduce(t)[1]for t in rows);G=[];S=x[:]
        def and_(p,q):
            G.append((p,q));S.append(combine(S,p)&combine(S,q));return 1<<(len(S)-1)
        if j%4==0: O=[and_(a,b^c),and_(a,b^d)]
        elif j%4==1:
            h=and_(a,b);O=[and_(h,c^d),and_(h,d)^a]
        elif j%4==2:
            u=and_(a^b,c);v=and_(a^b,d);O=[u^v,u,v^b]
        else:O=[and_(a,b)^and_(c,d),and_(a,c)^and_(b,d)]
        O=[z^r.randrange(1<<len(x))for z in O]
        t=[combine(S,z)for z in O];ref=Certificate(n,tuple(G),tuple(O))
        assert verify(ref,t);out.append((n,t,ref))
    return out

def main(o):
    train=panel(530110,o.train);test=panel(530211,o.test)
    # Ensure no duplicate target tuple across train and held-out.
    tr={tuple(t)for n,t,_ in train}
    test=[(n,t,ref)for n,t,ref in test if tuple(t)not in tr]
    budget=dict(beam=o.beam,max_gates=o.gates,max_dimension=9,products_cap=o.cap)
    start=time.monotonic();policies=learn([(n,t)for n,t,_ in train],**budget);p=policies[0];rows=[]
    for n,t,ref in test:
        base=anf_baseline(n,t);winner,me=apply_policy(n,t,p,**budget)
        direct,md=discover(n,t,rule='target',**budget)
        fixed,mf=discover(n,t,rule='balanced',**budget)
        assert verify(winner,t)
        if direct:assert verify(direct,t)
        if fixed:assert verify(fixed,t)
        rows.append(dict(target=t,baseline=base.and_count,hidden_reference=ref.and_count,selected=winner.and_count,
            direct=min(base.and_count,direct.and_count)if direct else base.and_count,
            fixed=min(base.and_count,fixed.and_count)if fixed else base.and_count,refused=me['refused'],
            products=me['products'],direct_products=md['products'],fixed_products=mf['products'],
            certificate=winner.to_dict(),symmetries=me.get('symmetry_generators',0)))
    result=dict(train_seed=530110,heldout_seed=530211,budget=budget,training=[asdict(x)for x in policies],winner=p.rule,
       test_cases=len(rows),baseline_total=sum(x['baseline']for x in rows),selected_total=sum(x['selected']for x in rows),
       fixed_total=sum(x['fixed']for x in rows),direct_total=sum(x['direct']for x in rows),wins=sum(x['selected']<x['baseline']for x in rows),
       ties=sum(x['selected']==x['baseline']for x in rows),hidden_reference_total=sum(x['hidden_reference']for x in rows),hidden_wins=sum(x['selected']<x['hidden_reference']for x in rows),hidden_ties=sum(x['selected']==x['hidden_reference']for x in rows),hidden_losses=sum(x['selected']>x['hidden_reference']for x in rows),refusals=sum(x['refused']for x in rows),rows=rows,seconds=time.monotonic()-start)
    shift=[];rr=random.Random(530322)
    for _ in range(8):
        n=4;t=[rr.randrange(1<<16)for j in range(3)];c,m=apply_policy(n,t,p,**budget);base=anf_baseline(n,t)
        assert verify(c,t)
        # One bit of a target is changed while keeping the certificate unchanged.
        bad=t[:];bad[0]^=1
        assert not verify(c,bad)
        shift.append(dict(target=t,cost=c.and_count,baseline=base.and_count,refused=m['refused'],tamper_rejected=True))
    result['unstructured_holdout']=shift
    Path(o.output).write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k not in ('rows','unstructured_holdout')})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--train',type=int,default=8);p.add_argument('--test',type=int,default=16);p.add_argument('--beam',type=int,default=8);p.add_argument('--gates',type=int,default=4);p.add_argument('--cap',type=int,default=150000);main(p.parse_args())
