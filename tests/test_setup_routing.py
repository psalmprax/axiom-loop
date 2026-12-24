from unittest import TestCase
from axiom_loop.investigation.setup_routing import fit,select


class ColdStartTests(TestCase):
    def test_requires_available_candidate(self):
        rows=[dict(features=[d,2,q,31],
                   train_cost_ns=dict(dense_cache=800,certified=10,direct=2000))
              for d in (16,32,64) for q in (1,16,256)]
        model=fit(rows)
        self.assertEqual(select(model,32,2,16,31),"certified")
        self.assertIn(select(model,32,None,16,31),("direct","dense_cache"))
