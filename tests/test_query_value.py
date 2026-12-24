import unittest
import numpy as np
from axiom_loop.investigation.query_value import learn,features,acquire
from axiom_loop.research.verify import execute


class QueryTests(unittest.TestCase):
    def test_no_hidden_execution(self):
        b=[(p,) for p in (0,1,2,3,4,5,6,7)]
        q=[(1,2,3),(-1,4,0),(5,3,-4)]
        x=np.stack([features(b,q)]*4)
        r=np.tile([0.,-1.,0.],(4,1))
        teacher,rl=learn(x,r,77,steps=8)
        for policy in (rl,teacher,'longest','diverse','balanced','fixed'):
            for target in b:
                asked=[]
                ans=acquire(b,q,lambda a:asked.append(a) or execute(target,a),policy)
                self.assertEqual(b[ans['pick']],target)
                self.assertEqual(len(set(asked)),len(asked))
                self.assertLessEqual(len(asked),2)
                self.assertEqual(ans['executions'],8+(len(q)-1)*ans['first_size']*(len(asked)==2))
                ans_es=acquire(b,q,lambda a:execute(target,a),policy,early_stop=True)
                self.assertEqual(b[ans_es['pick']],target)
                self.assertLessEqual(ans_es['executions'],ans['executions'])
        self.assertIsNone(acquire(b,q,lambda a:[1000],rl)['pick'])
        with self.assertRaises(ValueError):features(b,q*2)

    def test_native_ranker(self):
        from axiom_loop.investigation.query_value import Ranker,NativeRanker
        import random
        rng=random.Random(107)
        r=Ranker(np.random.default_rng(108).normal(size=338))
        native=NativeRanker(r)
        for _ in range(120):
            b=[[rng.randrange(24) for _ in range(rng.randint(1,25))] for _ in range(8)]
            q=[]
            while len(q)<12:
                x=[rng.randint(-10,10) for _ in range(rng.randint(1,9))]
                if x not in q:q.append(x)
            np.testing.assert_allclose(native.score(b,q,native.weights),features(b,q)@r.weights,
                                       atol=1e-12,rtol=1e-12)
            self.assertEqual(native.choose(b,q),r.choose(b,q))
        for bad in [q*2,[(1,),()],[(1,),(11,)],[(1,),(2**100,)],q[:1]]:
            with self.assertRaises(ValueError):native.choose(b,bad)
        with self.assertRaises(ValueError):native.choose(b[:-1]+[[24]],q)
        self.assertEqual(NativeRanker(Ranker(np.zeros(338)),native.score).choose(b,q),0)

    def test_latent_folding(self):
        from axiom_loop.investigation.query_value import fit_latent
        rng=np.random.default_rng(77)
        x=rng.normal(size=(64,12,10))
        observations=x@rng.normal(size=(10,6))
        reward=observations[...,0]
        model=fit_latent(x,observations,reward)
        latent=model.predict(x)
        scores=x@model.deploy().weights
        np.testing.assert_allclose(scores-scores.mean(axis=1,keepdims=True),latent@model.head,atol=1e-10)
        self.assertLess(np.mean((model.target(observations)-latent)**2),.01)
        with self.assertRaises(ValueError):fit_latent(x,observations*0,reward)

    def test_acquisition_preserves_feature_map_and_label_budget(self):
        from axiom_loop.investigation.query_value import Ranker,NativeRanker,rich_features
        beam=[(i,) for i in range(8)]
        menu=[(1,2),(-2,4,0),(1,3,-4)]
        basic=Ranker(np.zeros(338))
        rich=Ranker(np.zeros(1274),rich_features)
        trained=Ranker(np.random.default_rng(16).normal(size=1274),rich_features)
        for policy in (basic,NativeRanker(basic),rich,trained):
            for target in beam:
                for stop in (False,True):
                    asked=[]
                    def observe(q):
                        asked.append(q)
                        return execute(target,q)
                    result=acquire(beam,menu,observe,policy,early_stop=stop)
                    self.assertEqual(result['actions'][0],policy.choose(beam,menu))
                    self.assertEqual(asked,[menu[i] for i in result['actions']])
                    self.assertLessEqual(len(asked),2)
                    self.assertEqual(len(set(asked)),len(asked))
                    self.assertEqual(beam[result['pick']],target)
        self.assertIsNone(acquire(beam,menu,lambda q:[1000],rich,early_stop=True)['pick'])

    def test_budgeted_probes_charge_only_actual_candidate_executions(self):
        from unittest.mock import patch
        from axiom_loop.investigation import query_value as qv
        beam=[(i,) for i in range(8)]
        menu=[(0,), (1,2), (-2,4,0), (1,3,-4)]
        policy=qv.Ranker(np.zeros(1274),qv.rich_features)
        for budget in (1,2,4):
            for target in beam:
                observed=[]
                def observe(q):
                    observed.append(q)
                    return execute(target,q)
                with patch.object(qv,'output',wraps=qv.output) as run:
                    result=qv.acquire(beam,menu,observe,policy,early_stop=True,max_probes=budget)
                    self.assertEqual(result['executions'],run.call_count)
                    self.assertEqual(len(set((c.args[0],c.args[1]) for c in run.call_args_list)),
                                     run.call_count)
                self.assertLessEqual(len(observed),2)
                self.assertEqual(beam[result['pick']],target)
        first,cols,used,_=qv.ranked_probe(beam,menu,policy,max_probes=4)
        self.assertEqual(len(set(cols[first])),8)
        self.assertLessEqual(used,32)
        for bad in (False,0,1.2,5):
            with self.assertRaises(ValueError):
                qv.acquire(beam,menu,observe,policy,max_probes=bad)
