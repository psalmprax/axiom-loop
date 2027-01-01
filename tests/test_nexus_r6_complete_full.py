import json,hashlib,unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'runs/nexus-r6'
class CompleteCost58ReceiptTests(unittest.TestCase):
    def test_matched_full_panel_and_benchmark_binding(self):
        raw=(P/'cost58-full-replay.json').read_bytes();r=json.loads(raw);b=json.loads((P/'benchmark-889q-instruction-efficiency.json').read_bytes())
        self.assertEqual(hashlib.sha256(raw).hexdigest(),b['full_replay_sha256']);self.assertEqual(r['candidate_sha256'],b['candidate_raw_sha256'])
        self.assertTrue(r['passed']);self.assertEqual(r['width'],889);self.assertEqual(r['instructions'],49659761);self.assertEqual(r['static_T_like'],334710)
        rows=r['batches'];self.assertEqual([x['batch']for x in rows],list(range(50)));self.assertEqual(sum(x['shots']for x in rows),102400)
        self.assertTrue(all(not any(x[k]for k in ('value_errors','raw_phase_errors','exclusive_phase_errors','mask_errors','ancilla_errors'))for x in rows))
        self.assertEqual(sum(x['active_T_total']for x in rows),34220555621);self.assertEqual(sum(x['active_instruction_total']for x in rows),3926100815452)
        self.assertEqual(r['official_failure_count'],0);self.assertEqual(r['partial_core_score_decimal'],b['partial_core_score_decimal'])
    def test_adapter_paired_output_digests(self):
        r=json.loads((P/'complete-adapter-receipt.json').read_bytes());self.assertTrue(r['passed']);self.assertTrue(r['complete_decoder']);self.assertFalse(r['score_improvement']);self.assertFalse(r['admitted'])
        for name,d in r['results'].items():
            b=d['build'];self.assertEqual(b['old_instructions']-b['candidate_instructions'],b['removed_instructions']);self.assertEqual(b['removed_instructions'],2*d['independent_verified_pairs'])
            self.assertTrue(d['native']['all_output_digests_and_active_T_equal'])
            for panel in d['native']['panels']:
                self.assertEqual(panel['shots_each'],4096);self.assertEqual(panel['failure_count_each'],0);self.assertLess(panel['candidate_active_instructions'],panel['source_active_instructions'])
                for batch in panel['batches']:
                    for key in ('value_digest','ancilla_digest','phase_digest','mask_digest','active_T_total'):
                        self.assertEqual(batch['source'][key],batch['candidate'][key])
