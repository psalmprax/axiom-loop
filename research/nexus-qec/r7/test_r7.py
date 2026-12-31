import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import stim
import adapter
from campaign import Campaign
import budget
from execution import audit_counts
from flows import verify_live
import logical
from report import summarize
import risk


class Tests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(logical.shortest(), ["0202","2020"])
        self.assertEqual(logical.action(logical.SWAP_ROUTE), logical.GOAL)
        with self.assertRaises(ValueError):
            logical.circuit("02","z",True)

    def test_contract(self):
        for config in [dict(word="02",native=True),dict(word="2020",native=1),
                       dict(word="2020",native=True,shots=1)]:
            with self.assertRaises(ValueError):
                adapter.canonical_config(config)

    def test_flow_rejects_missing_transversal(self):
        c = logical.circuit("2020","z",True)
        verify_live(c)
        bad = stim.Circuit()
        removed = False
        for op in c:
            if not removed and op.name == "CX" and len(op.targets_copy())==18:
                removed = True
                continue
            bad.append(op)
        self.assertTrue(removed)
        with self.assertRaises(ValueError):
            verify_live(bad)

    def test_fault_disagreement(self):
        c,_ = logical.noisy(logical.circuit("2020","x",True))
        table, count = logical.single_faults(c)
        self.assertEqual(count,13515)
        self.assertEqual(table[bytes((c.num_detectors+7)//8)],0)
        with patch.object(logical,"propagate",return_value={0:1}):
            with self.assertRaises(ValueError):
                logical.single_faults(c)

    def test_no_undetected_logical_fault(self):
        c,_ = logical.noisy(logical.circuit("2020","z",True))
        bad = stim.Circuit()
        injected = False
        for op in c:
            if not injected and op.name=="M":
                bad.append("CORRELATED_ERROR", [stim.target_x(q) for q in logical.patch(3)[-1]["x"]], .001)
                injected = True
            bad.append(op)
        self.assertTrue(injected)
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            logical.single_faults(bad)

    def test_counts(self):
        c = logical.circuit("2020","x",True)
        for counts,shots in [({},0),({"00":1},1),({"?"*c.num_measurements:1},1),
                             ({"0"*c.num_measurements:1},2)]:
            with self.assertRaises(ValueError):
                audit_counts(c,counts,shots)

    def test_budget_verifier(self):
        budget.verify((1,3,4,8),[(0,1)])
        with self.assertRaises(ValueError):
            budget.verify((1,3,4,8),[(1,0)])

    def test_stable_choice(self):
        def row(n):
            return [dict(scope="a",empirical_error=dict(shots=100,fails=n),
                         resources={"a":n})]
        class Example(Campaign):
            def __init__(self):
                pass

            def config(self, key):
                return {"word":key}

            def resultset(self, key):
                return row({"a":5,"b":4,"c":9}[key])
        with patch("engine.Engine.choose",return_value=("a",["a","b"])):
            self.assertEqual(Campaign.choose(Example(),"c",[],0)[0],"b")

    def test_evidence(self):
        folder = Path(__file__).parent/"evidence"
        self.assertEqual(risk.audit(folder),json.loads((folder/"risk.json").read_text()))
        with tempfile.TemporaryDirectory() as work:
            for basis in "xz":
                r = json.loads((folder/f"{basis}.json").read_text())
                r["new_graph_sha256"] = "0"*64
                (Path(work)/f"{basis}.json").write_text(json.dumps(r))
            with self.assertRaises(ValueError):
                risk.audit(work)

    def test_no_incomplete_report(self):
        with self.assertRaises(ValueError):
            summarize(dict(state="budget"))


if __name__ == "__main__":
    unittest.main()
