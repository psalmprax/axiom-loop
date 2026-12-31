import hashlib
import itertools
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from axiom_loop.nexus.admission_r5 import closure, audited_snapshot, verify_run
from axiom_loop.nexus.ledger import Ledger, Conflict

class AdmissionTests(unittest.TestCase):
    def test_graph_complete_and_adversarial(self):
        n = {0, 1, 2, 3}
        p = {0: [], 1:[0], 2:[0], 3:[1, 2]}
        v = {i:['pass'] for i in n}
        self.assertTrue(all(closure(n,p,v)[0].values()))
        v[0].append('fail')
        self.assertFalse(any(closure(n,p,v)[0].values()))
        v[0]=[]
        self.assertFalse(any(closure(n,p,v)[0].values()))
        with self.assertRaises(ValueError): closure(n,{**p,0:[3]},v)
        with self.assertRaises(ValueError): closure(n,{**p,3:[1,1]},v)
        with self.assertRaises(ValueError): closure(n,{**p,3:[4]},v)
    def test_actual_late_refusal_and_stale_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'ledger.sqlite'
            with Ledger(path,8) as l:
                a=l.evidence('p',{'root':True});l.verify_evidence(a,'v','pass',{'checked':True})
                b=l.evidence('q',{'derived':True},sources=[a]);l.verify_evidence(b,'v','pass',{'checked':True})
                old=l.tip();self.assertTrue(audited_snapshot(path,old)['accepted'][b])
                l.verify_evidence(a,'v2','fail',{'contradiction':True});new=l.tip()
                self.assertTrue(l.accepted(b)) # old API is only local
                self.assertFalse(audited_snapshot(path,new)['accepted'][b])
                with self.assertRaises(Conflict): audited_snapshot(path,old)
    def test_exhaustive_four_nodes_against_independent_ancestor_oracle(self):
        n=range(4); edges=[(a,b) for a in n for b in n if a<b]; verdict_options=([],['pass'],['pass','fail'])
        for mask in range(1<<len(edges)):
            p={i:[] for i in n}; reach=[[a==b for b in n]for a in n]
            for k,(a,b) in enumerate(edges):
                if mask>>k&1:p[b].append(a);reach[a][b]=True
            for k in n:
                for a in n:
                    for b in n:reach[a][b]|=reach[a][k] and reach[k][b]
            for vs in itertools.product(verdict_options,repeat=len(n)):
                result,_=closure(set(n),p,dict(enumerate(vs)))
                self.assertEqual(result,{b:all(vs[a]==['pass'] for a in n if reach[a][b])for b in n})

if __name__=='__main__':unittest.main()
