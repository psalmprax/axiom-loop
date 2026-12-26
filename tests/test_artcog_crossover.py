import copy
import io
import unittest
from scripts.artcog_crossover import *

class TestCrossover(unittest.TestCase):
    def records(self, **kw):
        base=dict(schema=SCHEMA, model_id="m", checkpoint_revision="r",hardware_id="h",backend="a",threads=1,batch=1,length=8,samples_us=[100, 110,120],mode="measured")
        base.update(kw)
        return [dict(base,path=p) for p in SCORER_PATHS]

    def test_matched_prices(self):
        a,b=self.records(),self.records(backend="b",samples_us=[50,55,60])
        self.assertEqual(measured_ratios(a,b),{(8,p):2 for p in SCORER_PATHS})
        for bad in (self.records(model_id="wrong"),self.records(hardware_id="wrong"),self.records(mode="simulated"),b[:2]):
            with self.assertRaises(ValueError): measured_ratios(a,bad)

    def test_invalid_prices(self):
        for bad in (self.records(samples_us=[float("nan")]),self.records(samples_us=[0]),self.records(samples_us=[-1]),self.records(length=True), self.records(threads=0)):
            with self.assertRaises(ValueError):validate_trace(bad)
        mixed=self.records()
        mixed[0]["hardware_id"]="different"
        with self.assertRaises(ValueError):validate_trace(mixed)

    def test_whole_event_accounting(self):
        _,p=validate_trace(self.records())
        events=[dict(kind="model",length=8,path=path,cost_us=110) for path in SCORER_PATHS]
        events+=[dict(kind="search",cost_us=50),dict(kind="judge",cost_us=100,verified=True,evidence_id="independent")]
        a=price_trace(events,p,480)
        self.assertEqual((a["spent_us"],a["events"],a["recorded_solve"]),(480,5,True))
        self.assertFalse(price_trace(events,p,479.9)["recorded_solve"])
        self.assertEqual(price_trace(events,p,479.9)["spent_us"],380)
        self.assertEqual(price_trace(events,p,315,2)["spent_us"],315)
        self.assertTrue(price_trace(events,p,315,2)["recorded_solve"])
        self.assertFalse(price_trace(events[:-1],p,10000,4)["recorded_solve"])
        self.assertEqual(price_trace(events[:-1],p,10000,4)["reason"],"trace_exhausted")
        with self.assertRaises(ValueError):price_trace(events,{(8,"fresh"):100},0)
        with self.assertRaises(ValueError):price_trace([dict(kind="judge",cost_us=-1)],p,0)
        with self.assertRaises(ValueError):price_trace([dict(kind="search",cost_us=1,verified=True,evidence_id="x")],p,10)

    def test_paired_bootstrap(self):
        rows=[dict(family=f,task_id=str(i),candidate=True,baseline=False) for f in ("a","b") for i in range(10)]
        self.assertEqual(paired_interval(rows)["lower95"],1)
        with self.assertRaises(ValueError):paired_interval(rows+rows)
        for r in rows:r["baseline"]=True
        self.assertEqual(paired_interval(rows)["difference"],0)

    def test_memory_chain(self):
        ns=dict(source="r",checker="c",contract="v")
        a=append_memory([],ns,kind="proposal",task_id="t",candidate="p",evidence_id="e")
        b=append_memory(a,ns,kind="counterexample",task_id="t",candidate="p",evidence_id="e2")
        self.assertEqual(len(a),1)
        self.assertEqual(validate_memory(b,ns),b[-1]["digest"])
        changed=copy.deepcopy(b);changed[0]["candidate"]="tamper"
        with self.assertRaises(ValueError):validate_memory(changed,ns)
        with self.assertRaises(ValueError):validate_memory(b,dict(ns,checker="different"))
        with self.assertRaises(ValueError):append_memory(b,ns,kind="verified",task_id="t",candidate="p",evidence_id="e3")
        with self.assertRaises(ValueError):append_memory(b,ns,kind="proposal",task_id="t",candidate="p",evidence_id="e")
        stream=io.StringIO()
        head=dump_memory(stream,b,ns)
        stream.seek(0)
        self.assertEqual(load_memory(stream,ns,expected_head=head),b)
        stream.seek(0)
        with self.assertRaises(ValueError):load_memory(stream,ns,expected_head=a[-1]["digest"])

    def test_fixture(self):
        result=fixture()
        self.assertTrue(result["checks_passed"])
        self.assertEqual(result["mode"],"fixture")
        self.assertFalse(result["factor_replay"]["1"]["recorded_solve"])
        self.assertTrue(result["factor_replay"]["2"]["recorded_solve"])

if __name__=="__main__":
    unittest.main()
