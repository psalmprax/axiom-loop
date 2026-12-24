from unittest import TestCase
from copy import deepcopy
from axiom_loop.investigation.runner_transfer import evaluate, guard_target, replay_guard, BASE


def runner(worker, flag, error):
    return dict(job=worker,worker=str(worker),benchmark="same",
                records=[dict(shape=[m,256,256],amx_available=flag,
                     median_ns={BASE:100,"alternative":50},
                     errors={BASE:{"max_abs":0},"alternative":{"max_abs":error}})
                         for m in (1,4,16)])


class TransferTests(TestCase):
    def test_held_out_error(self):
        source=runner(1,True,.02)
        target=runner(2,False,.25)
        reports=[source,target]
        output=evaluate(reports)
        self.assertFalse(output["consistent"])
        self.assertEqual(len(replay_guard(reports,output)),3)
        self.assertEqual(guard_target("alternative",{BASE:0,"alternative":.02}),"alternative")
        self.assertEqual(guard_target("alternative",{BASE:0,"alternative":.25}),BASE)
        with self.assertRaises(ValueError):
            guard_target("alternative",{BASE:0,"alternative":float("nan")})
        with self.assertRaises(ValueError):
            evaluate([source,source])
        forged=deepcopy(output)
        forged["consistent"]=True
        with self.assertRaises(ValueError):
            replay_guard(reports,forged)

    def test_matched_calibration_and_holdout(self):
        from axiom_loop.investigation.runner_transfer import calibrated_transfer
        jobs=[runner(1,True,.02),runner(2,False,.02)]
        for job in jobs:
            template=job["records"][0]
            job["records"]=[dict(deepcopy(template),shape=[m,n,n])
                           for m in (1,4,16,32) for n in (256,768,1024)]
        record=calibrated_transfer(jobs)
        self.assertFalse(record["consistent"])  # Identical method choices, not a win.
        self.assertTrue(all(t["quality"] and t["ratio"]==1 for t in record["targets"]))
        self.assertTrue(all(len(t["rows"])==9 and len(t["calibration"])==3
                            for t in record["targets"]))
        self.assertTrue(all(r["shape"][0]!=4 for t in record["targets"] for r in t["rows"]))
        for row in jobs[1]["records"]:
            if row["shape"][0]==4:
                row["errors"]["alternative"]["max_abs"]=.25
        record=calibrated_transfer(jobs)
        self.assertTrue(all(set(r["picks"].values())=={BASE}
                            for r in record["targets"][1]["rows"]))
