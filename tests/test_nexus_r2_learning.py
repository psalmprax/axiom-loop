"""Replays frozen feedback artifacts and the actual production dispatch boundary."""
from pathlib import Path
import copy
import hashlib
import json
import tempfile
import os
import unittest
from axiom_loop.nexus import learning
from axiom_loop.nexus import learning_fixtures as fixtures
import os

P=Path(__file__).parent
RUN=Path(os.environ.get("NEXUS_R2_OUTPUT","nonexistent"))/"study-artifacts"/"learning"
REPO_ROOT=Path(os.environ.get("NEXUS_REPO_ROOT",str(P.parent.parent/"repositories")))
REPOS={slug:str(REPO_ROOT/slug)for slug in learning.PINS}

@unittest.skipUnless((RUN/"checkpoint.json").is_file() and all(Path(p).is_dir()for p in REPOS.values()),"R2 study artifacts and pinned checkouts not provided")
class LearningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study=json.loads((RUN/"study.json").read_text())
        cls.ck=learning.load_checkpoint(RUN/"checkpoint.json",cls.study["artifacts"]["checkpoint"])
        cls.hold=learning.load_split("holdout.json",learning.HOLD_SHA)["cases"]
        cls.plan=json.loads((RUN/"holdout-route-plan.json").read_text())

    def test_exact_frozen_fixture_generation(self):
        for split,file,sha in (("development","development.json",learning.DEV_SHA),("structural_holdout","holdout.json",learning.HOLD_SHA)):
            raw=(json.dumps(fixtures.make_split(split),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),sha)
            self.assertEqual(raw,learning.fixture_bytes(file))

    def test_immutable_artifact_commits(self):
        files={"development_receipt":"development-receipt.json","checkpoint":"checkpoint.json",
            "holdout_route_plan":"holdout-route-plan.json","holdout_receipt":"holdout-receipt.json"}
        for k,f in files.items():
            self.assertEqual(hashlib.sha256((RUN/f).read_bytes()).hexdigest(),self.study["artifacts"][k])

    def test_portable_predictor_replays_all_frozen_decisions(self):
        for model in self.ck["models"]:
            chosen=[learning.predict_route(c["observed"],model)["arm"]for c in self.hold]
            self.assertEqual(chosen,self.plan["route_plans"][f"learned_seed{model['seed']}"])

    def test_operational_dispatch_default_and_experimental(self):
        case=next(c for c in self.hold if c["family"]=="hold_block")
        receipt=learning.dispatch_observed(case["observed"],self.ck,REPOS)
        self.assertEqual(receipt["status"],"certified")
        self.assertEqual(receipt["verification"]["tensor"],case["truth"])
        self.assertLessEqual(receipt["attempts"],8)
        self.assertLessEqual(receipt["calls"],2)
        learned=learning.dispatch_observed(case["observed"],self.ck,REPOS,policy="learned_seed11")
        expected=self.plan["route_plans"]["learned_seed11"][self.hold.index(case)]
        self.assertEqual(learned["route_receipts"][0]["arm"],expected)
        self.assertLessEqual(learned["attempts"],8)
        self.assertEqual(learned["calls"],1)

    def test_no_anchor_refused(self):
        case=next(c for c in self.hold if c["family"]=="hold_no_anchor")
        r=learning.dispatch_observed(case["observed"],self.ck,REPOS)
        self.assertEqual(r["status"],"refused")
        self.assertNotIn("candidate",r)

    def test_tampered_checkpoint_refused(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/"checkpoint.json";p.write_bytes((RUN/"checkpoint.json").read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"content commitment mismatch"):
                learning.load_checkpoint(p,self.study["artifacts"]["checkpoint"])

    def test_source_pins_and_protected_output(self):
        for row in self.study["sources"]:
            slug=row["repository"].split("/")[1]
            self.assertEqual(row["revision"],learning.PINS[slug])
            self.assertEqual(hashlib.sha256((Path(REPOS[slug])/row["path"]).read_bytes()).hexdigest(),row["sha256"])
        bad={**REPOS,"study_output":str(Path(learning.__file__).parent)}
        with self.assertRaisesRegex(ValueError,"outside protected learning module"):
            learning.run_study(bad)

    def test_honest_outcome_and_controls(self):
        self.assertTrue(self.study["passed"])
        self.assertFalse(self.study["scoped_improvement_established"])
        self.assertFalse(self.study["universal_superiority_established"])
        self.assertEqual(self.study["holdout_metrics"]["fixed_split_portfolio"]["qualified"],79)
        self.assertEqual([self.study["holdout_metrics"][f"learned_seed{s}"]["qualified"]for s in learning.MODEL_SEEDS],[59,51,51])
        self.assertEqual(self.study["negative_controls"]["negative_route_qualifications"],0)

if __name__=="__main__":unittest.main()
