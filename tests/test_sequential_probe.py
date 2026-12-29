import unittest
from axiom_loop.investigation.sequential_probe import deploy
from axiom_loop.research.verify import execute

class SequentialTests(unittest.TestCase):
    def test_two_stage(self):
        programs=[(p,) for p in (0,1,2,3,4,5,6,7)]
        queries=[(1,2),(3,2,1),(-1,0,3),(5,5,2)]
        known=[]
        for target in programs:
            known.clear()
            got=deploy(programs,queries,lambda q:known.append(q) or execute(target,q))
            self.assertEqual(len(set(known)),2)
            self.assertEqual(got['answer'],target)
            self.assertEqual(got['executions'],32)
        got=deploy(programs,queries,lambda q:(999999,))
        self.assertEqual(got['status'],'out_of_pool')
        self.assertIsNone(got['answer'])

    def test_exact_planners_match_legacy(self):
        import random
        rng=random.Random(9203)
        for _ in range(100):
            programs=[tuple(rng.randrange(24) for _ in range(rng.randint(1,5))) for _ in range(8)]
            queries=list(dict.fromkeys(tuple(rng.randint(-10,10) for _ in range(rng.randint(1,9)))
                                       for _ in range(12)))
            for heuristic in (None,'fixed','longest','diverse'):
                for src in (programs[0],programs[-1],None):
                    obs=lambda q: (9999999999,) if src is None else execute(src,q)
                    reference=deploy(programs,queries,obs,heuristic=heuristic)
                    for planning in ('lazy','bounded','incremental'):
                        got=deploy(programs,queries,obs,heuristic=heuristic,planning=planning)
                        self.assertLessEqual(got.pop('executions'),reference['executions'])
                        self.assertEqual(got,{k:v for k,v in reference.items() if k!='executions'})

    def test_invalid_planner(self):
        with self.assertRaises(ValueError):
            deploy([(0,)]*8,[(1,),(2,)],lambda q:q,planning='unknown')

    def test_repeated_hypotheses_and_invalid_output(self):
        programs=[(8,8,8,8,8)]*4+[(0,)]*4
        queries=[(10,),(9,),(8,),(-10,)]
        for src in programs[::4]:
            reference=deploy(programs,queries,lambda q:execute(src,q))
            result=deploy(programs,queries,lambda q:execute(src,q),planning='incremental')
            self.assertLessEqual(result.pop('executions'),reference.pop('executions'))
            self.assertEqual(result,reference)

    def test_existing_predictor_policy_matches(self):
        import numpy as np
        class FixedPredictor:
            def encode(self,x):
                return x
        programs=[(p,) for p in (0,1,2,3,4,5,6,7)]
        queries=[(1,2),(3,2,1),(-1,0,3),(5,5,2)]
        from axiom_loop.investigation.sequential_probe import context
        weights=np.ones(context(programs,queries).shape[1])
        for src in programs:
            args=dict(predictor=FixedPredictor(),weights=weights)
            baseline=deploy(programs,queries,lambda q:execute(src,q),**args)
            got=deploy(programs,queries,lambda q:execute(src,q),planning='incremental',**args)
            self.assertLessEqual(got.pop('executions'),baseline.pop('executions'))
            self.assertEqual(got,baseline)
