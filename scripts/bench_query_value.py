"""Matched two-label policies. Independent episode seeds, all possible sources."""
from time import perf_counter
import json
from collections import Counter
import random
import numpy as np
import dsl
from bench_predictive_queries import data
from axiom_loop.investigation.query_value import features,learn,acquire,NativeRanker,fit_latent
from axiom_loop.investigation.predictive_queries import observation


def run():
    start=perf_counter()
    train=data(79321,3,1792)['tasks']
    x=[];y=[];views=[]
    for beam,questions in train:
        x.append(features(beam,questions))
        rewards=[]
        panel=[]
        for q in questions:
            answers=[tuple(dsl.run(p,q)) for p in beam]
            panel.append(observation(answers))
            groups=Counter(answers)
            # Expected saved second-round executions with a uniform source.
            rewards.append(-sum(n*n for n in groups.values() if n>1)/64)
        y.append(rewards)
        views.append(panel)
    x,y=np.array(x),np.array(y)
    teacher,rl=learn(x,y,1901)
    _,shuffled=learn(x,y,1901,shuffled=True)
    aligned=fit_latent(x,np.array(views),y)
    permuted=fit_latent(x,np.array(views),y,shuffle_seed=1993)
    training=perf_counter()-start
    start=perf_counter()
    native=NativeRanker(rl)
    build_seconds=perf_counter()-start
    plans=dict(teacher=teacher,rloo=rl,native_rloo=native,shuffled=shuffled,
               latent=NativeRanker(aligned.deploy(),native.score),
               permuted=NativeRanker(permuted.deploy(),native.score),
               longest='longest',diverse='diverse',balanced='balanced',fixed='fixed')
    output=[]
    all_pairs=[]
    for seed in (82501,82502,82503):
        g=random.Random(seed+401)
        cases=data(seed,4,320)['tasks']
        test_x=np.stack([features(beam,qs) for beam,qs in cases])
        test_views=np.array([[observation([dsl.run(p,q) for p in beam]) for q in qs]
                             for beam,qs in cases])
        target=aligned.target(test_views)
        diagnostic=dict(zero=float(np.mean(target**2)))
        for key,model in [('aligned',aligned),('permuted',permuted)]:
            pred=model.predict(test_x)
            diagnostic[key]=float(np.mean((pred-target)**2))
        scores={name:Counter() for name in plans}
        pairs=[]
        for index,(beam,qs) in enumerate(cases):
            judge=[]
            while len(judge)<32:
                q=[g.randint(-9,9) for _ in range(g.randint(1,9))]
                if q not in qs and q not in judge and q not in ([0,1],[1,0]):
                    judge.append(q)
            truth=[[dsl.run(p,q) for q in judge] for p in beam]
            choices=[(name,policy) for name,policy in plans.items()]
            j=index%len(choices)
            per={}
            for name,policy in choices[j:]+choices[:j]:
                start=perf_counter()
                totals=Counter()
                for source in range(8):
                    result=acquire(beam,qs,lambda q:dsl.run(beam[source],q),policy)
                    chosen=result['pick']
                    if chosen is None:
                        raise ArithmeticError('the true source was excluded')
                    totals.update(correct=int(truth[chosen]==truth[source]),
                         executions=result['executions'],labels=len(result['actions']),
                         singleton=int(result['first_size']==1))
                totals['seconds']=perf_counter()-start
                scores[name].update(totals)
                per[name]=[totals['correct'],totals['executions']]
            if native.choose(beam,qs)!=rl.choose(beam,qs) or per['rloo']!=per['native_rloo']:
                raise ArithmeticError('native policy differs')
            pairs.append(per)
        all_pairs.extend(pairs)
        deltas={}
        for name in ('longest','diverse','balanced','teacher','shuffled'):
            d=np.array([p['rloo'][1]-p[name][1] for p in pairs])
            rng=np.random.default_rng(2026)
            means=rng.choice(d,(3000,len(d))).mean(axis=1)/8
            deltas[name]=dict(mean=float(d.mean()/8),paired_95=np.quantile(means,[.025,.975]).tolist())
        output.append(dict(seed=seed,latent_mse=diagnostic,tasks=len(cases),sources_per_task=8,results=scores,
                           rloo_execution_difference=deltas))
    # Resample whole menus, preserving dependence across the eight possible sources.
    paired={}
    for arm in ('latent','rloo'):
        for other in ('diverse','longest','teacher'):
            rng=np.random.default_rng(9981)
            differences=np.array([p[arm] for p in all_pairs])-np.array([p[other] for p in all_pairs])
            draws=rng.integers(len(all_pairs),size=(3000,len(all_pairs)))
            values=differences[draws].mean(axis=1)/8
            paired[arm+'-'+other]=dict(mean=(differences.mean(axis=0)/8).tolist(),
                paired_95=np.quantile(values,[.025,.975],axis=0).tolist())
    return dict(paired_columns=['correct','executions'],paired=paired,native_build_seconds=build_seconds,training_seconds=training,training_episodes=len(x),sampled_actions_per_arm=480*64*8,
                training_seed=1901,tests=output)
if __name__=='__main__':print(json.dumps(run(),indent=2))
