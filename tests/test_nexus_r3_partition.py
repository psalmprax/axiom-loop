"""Scoped exact quotient and fencing regressions for R3."""
import json
import math
import os
import unittest
from pathlib import Path
from axiom_loop.nexus import partition as p
from axiom_loop.nexus import partition_upgrade as r

class R3QuotientTests(unittest.TestCase):
    def test_exact_cardinalities(self):
        self.assertEqual(r.SINGLE_COUNT,23_538_138_624_000)
        self.assertEqual(r.PAIR_COUNT,135_297_672_743_013_580_800_000)
        self.assertEqual(r.RAW_PAIR_COUNT,r.PAIR_COUNT*4095)
        for rank in [0,1,r.NORMALS-1,r.NORMALS,r.NORMALS**2,r.PAIR_COUNT-1]:
            self.assertEqual(r.pair_rank(r.pair_unrank(rank)),rank)
    def test_integer_bounds_and_order(self):
        for v in [-1,True,r.PAIR_COUNT,1.5]:
            with self.assertRaises(ValueError):r.pair_unrank(v)
        with self.assertRaises(ValueError):r.pair_rank(r.PairDesign(1,0,(0,)*12,0,tuple(range(12))))
    def test_exact_tensor_role_and_scale(self):
        l=p.Design(3,27,tuple(reversed(range(12))))
        b=p.Design(9,124,tuple(range(12)))
        d=r.canonical_pair(l,b)
        self.assertEqual(r.recover_pair(r.pair_tensor(d)),d)
        for a in [1,2,17,4095]:
            self.assertEqual(r.canonical_pair(*r.raw_representative(d,a)),d)
        e=r.canonical_pair(b,l)
        self.assertNotEqual(r.pair_rank(d),r.pair_rank(e))
        self.assertEqual(r.pair_tensor(d),tuple(zip(*r.pair_tensor(e))))
    def test_tamper_and_unknown(self):
        d=r.pair_unrank(12345678)
        t=[list(v) for v in r.pair_tensor(d)]
        t[2][4]=1 if t[2][4]!=1 else 2
        with self.assertRaises(ValueError):r.recover_pair(t)
        with self.assertRaises(ValueError):r.recover_single([1]*12)
        with self.assertRaises(ValueError):r.recover_pair([[0]*12]*12)
    def test_big_integer_partition_sampler(self):
        plan=r.PairPlan(samples=12);s=999999;it=plan.interval(s)
        self.assertGreater(it.start,2**64)
        digest,allr=r.advance(plan,s,0,p.ZERO_HASH,12)
        mid,a=r.advance(plan,s,0,p.ZERO_HASH,5)
        end,b=r.advance(plan,s,5,mid,12)
        self.assertEqual((end,a+b),(digest,allr))
        self.assertEqual(len(set(allr)),12)
        self.assertTrue(all(p.partition_owner(r.PAIR_COUNT,plan.shards,x)==s for x in allr))
    def test_receipt_optional(self):
        path=os.environ.get("NEXUS_R3_PARTITION_RECEIPT")
        if not path:
            f=Path(os.environ.get("NEXUS_R3_OUTPUT","nonexistent"))/"study-302.json"
            path=str(f) if f.is_file() else None
        if not path:self.skipTest("R3 partition receipt not supplied")
        d=json.loads(Path(path).read_text())
        d=d.get("result",d)
        self.assertTrue(d["passed"])
        self.assertEqual(d["charts"]["intersection_members"],[[0,1]])
        self.assertEqual(d["charts"]["independent_basis_column_checks"],589680)
        self.assertEqual(d["pair"]["actual_rank_roundtrips"],100000)
        self.assertEqual(d["partition"]["overlap"],0)
        self.assertEqual(d["partition"]["gap"],0)
        self.assertEqual(d["contention"]["duplicate_claims_refused"],8)
        self.assertEqual(d["resume"]["stale_actions_refused"],3)

if __name__=="__main__":unittest.main()
