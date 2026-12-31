"""Integration entrypoint tests against the pinned stage checkouts."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from axiom_loop.nexus import discovery
import os

ROOT = Path(__file__).resolve().parents[1]
REPOS = {slug: str(Path(os.environ.get("NEXUS_REPO_ROOT",ROOT.parent/"repositories"))/slug) for slug in discovery.PINS}

@unittest.skipUnless(all(Path(p).is_dir() for p in REPOS.values()), "pinned companion checkouts not provided")
class DiscoveryTrackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [discovery.run_case(i, REPOS) for i in range(69,85)]

    def test_exact_unit_coverage_and_expected_gate_outcomes(self):
        self.assertEqual([x["unit_id"] for x in self.rows], list(range(69,85)))
        self.assertTrue(all(x["passed"] for x in self.rows))
        self.assertEqual([x["unit_id"] for x in self.rows if x["receipt"]["status"]=="fail"],[72,75,78,82,84])
        self.assertEqual(sum(x["receipt"]["status"]=="pass" for x in self.rows),11)

    def test_repeatability_and_exact_json(self):
        replay=[discovery.run_case(i,REPOS)for i in range(69,85)]
        self.assertEqual(discovery._contract().canonical_bytes(self.rows), discovery._contract().canonical_bytes(replay))

    def test_frozen_fixture_commitment_and_fail_closed_tampering(self):
        raw=Path(discovery.__file__).with_name("holdout-panels.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), discovery.FROZEN_PANELS_SHA256)
        self.assertEqual(len(discovery._frozen_records()),16)
        sha=discovery.FROZEN_PANELS_SHA256
        try:
            discovery.FROZEN_PANELS_SHA256="0"*64
            discovery._frozen_records.cache_clear()
            with self.assertRaisesRegex(RuntimeError,"content commitment mismatch"):
                discovery.run_case(69, REPOS)
        finally:
            discovery.FROZEN_PANELS_SHA256=sha
            discovery._frozen_records.cache_clear()

    def test_true_independent_provenance(self):
        for row in self.rows:
            p=row["candidate"]["producer"]
            v=row["receipt"]["verifier"]
            self.assertEqual(p["repository"],"psalmprax/non-neural-program-search")
            self.assertEqual(v["repository"],"psalmprax/science")
            self.assertNotEqual(p["sha256"],v["sha256"])
            for source in row["sources"]:
                slug=source["repository"].split("/")[1]
                raw=(Path(REPOS[slug])/source["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),source["sha256"])
                self.assertEqual(source["revision"],discovery.PINS[slug])

    def test_shifted_holdout_requires_positive_training_but_failed_holdouts(self):
        row=self.rows[-1]
        self.assertEqual({x["name"]:x["passed"]for x in row["observed"]["checks"]},
                         {"scientia_training_completeness":True,
                          "scientia_disjoint_holdout":False,
                          "apedp_exact_law_equivalence":False,
                          "apedp_scalar_holdout":False})

    def test_unit_bounds_and_wrong_revision(self):
        for unit in (68,85,True):
            with self.assertRaises(ValueError): discovery.run_case(unit,REPOS)
        wrong=dict(REPOS)
        wrong["science"]=REPOS["non-neural-program-search"]
        with self.assertRaisesRegex(RuntimeError,"wrong pinned stage HEAD"):
            discovery.run_case(69,wrong)

if __name__=="__main__":
    unittest.main()
