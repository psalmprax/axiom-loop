from copy import deepcopy
from unittest import TestCase
from axiom_loop.investigation.linear_route import ARMS,compare,route


def rows(prefix):
    return [dict(case=f"{prefix}-{k}",family="dense" if k==1 else "rank",
                 dimension=8*k,order=k,index=n,ns={a:[100+10*i]*3 for i,a in enumerate(ARMS)})
            for k in (1,2,3,4) for n in (10,5000,10**9)]


class RouteTests(TestCase):
    def test_isolated_fit(self):
        c,h=rows("train"),rows("test")
        out=compare(c,h)
        self.assertFalse(out["promoted"])
        tampered=deepcopy(h)
        for r in tampered:
            r["ns"]["dense"]=[10000]*3
        changed=compare(c,tampered)
        self.assertEqual(changed["model"],out["model"])
        self.assertEqual([r["chosen"] for r in changed["holdout"]],
                         [r["chosen"] for r in out["holdout"]])
        with self.assertRaises(ValueError):
            compare(c,c)
        with self.assertRaises(ValueError):
            route(out["model"],0,0,1)
