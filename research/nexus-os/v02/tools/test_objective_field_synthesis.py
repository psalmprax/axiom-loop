"""Focused independent objective admission, exact replay and checkpoint tests."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import objective_field_synthesis as m

ROOT = Path(os.environ["NEXUS_OBJECTIVE_REPO"]).resolve()
BINARY = Path(os.environ["NEXUS_OBJECTIVE_BINARY"]).resolve()


class ObjectiveTests(unittest.TestCase):
    def test_portfolio(self):
        rows, _ = m.portfolio(ROOT)
        self.assertEqual(m.cost(rows['rank42_reset'])['cx'],1044)
        self.assertEqual(m.cost(rows['rank42_moving_incumbent'])['cx'],357)
        self.assertEqual(m.cost(rows['r6_chart0_canonicalized'])['cx'],411)
        self.assertEqual(m.cost(rows['r6_chart1_canonicalized'])['cx'],439)
        self.assertTrue(all(m.verify(g) for g in rows.values()))
        self.assertFalse(m.dominates(m.cost(rows['schoolbook']), m.cost(rows['rank42_moving_incumbent'])))
        self.assertFalse(m.dominates(m.cost(rows['rank42_moving_incumbent']),m.cost(rows['schoolbook'])))

    def test_invalid_objectives(self):
        for objective in ({}, dict(m.SIGNATURE,ensure='true'),dict(m.SIGNATURE,certify='approximate'),dict(m.SIGNATURE,inputs=['GF<8192>','GF<8192>'])):
            with self.assertRaises(ValueError):
                m.check_run(objective)

    def test_native_malformed(self):
        for s in ('', '33 0 12\n', '49 0 1 24\n', '33 0 36\n'):
            result = subprocess.run([str(BINARY),'1','1'], input=s, text=True, capture_output=True)
            self.assertNotEqual(result.returncode,0)

    def test_resume_and_controls(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json'
            a=m.run(ROOT,p,BINARY,10000,1)
            b=m.run(ROOT,p,BINARY,10000,1)
            self.assertEqual(a['history'],b['history'][:1])
            self.assertEqual(b['generation'],2)
            self.assertEqual(b['history'][1]['previous_cost'],a['best_cost'])
            self.assertEqual(b['history'][1]['parent_sha256'],m.digest(a))
            self.assertTrue(m.verify(b['best_gates']))
            self.assertNotEqual(a['history'][0]['seed'],b['history'][1]['seed'])
            for change in (
                lambda d: d['best_gates'].pop(),
                lambda d: d['best_cost'].update({'quantum_gates':0}),
                lambda d: d['source_hashes'].update({'native_binary':'bad'}),
                lambda d: d.update({'generation':9}),
                lambda d: d['history'][-1].update({'best_sha256':'invalid'}),
            ):
                corrupt=json.loads(json.dumps(b));change(corrupt);m.safe_write(p,corrupt)
                with self.assertRaises(ValueError):
                    m.run(ROOT,p,BINARY,1,1)
            m.safe_write(p,b)
            c=m.run(ROOT,p,BINARY,1,1)
            self.assertEqual(c['generation'],3)
            self.assertEqual(b['history'],c['history'][:2])

    def test_fresh_literal_verification(self):
        rows,_=m.portfolio(ROOT)
        result=m.fresh_verify(rows['rank42_moving_incumbent'],87601)
        self.assertEqual(result['fresh_dirty_state_checks'],256)
        self.assertTrue(result['boolean_anf_exact'])
        self.assertEqual(result['isolated_gate_omissions_rejected'],399)


if __name__ == '__main__':
    unittest.main()
