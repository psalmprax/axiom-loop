import tempfile,unittest,json
from pathlib import Path
from axiom_loop.core import Ledger,IntegrityError
from axiom_loop.research.cross_verified_workflow import Domain,run_review

def domain(name,safe=True):
    def eval_(recipe,tasks):
        return {"cost":sum(tasks)*(1 if recipe=="candidate" and safe else 2)}
    def compare(base,cand):
        return {"eligible":cand["cost"]<base["cost"],"rank":[cand["cost"]]}
    return Domain(name,("base","candidate"),"base",eval_,compare,lambda x:str(x))

class CrossVerifiedTests(unittest.TestCase):
    def test_domain_gates_are_separate_and_finite(self):
        with tempfile.TemporaryDirectory() as d:
            ledger=Ledger(Path(d)/"ledger")
            r=run_review([domain("a"),domain("b",False)],{"a":(1,2),"b":(1,2)},lambda n,i,seen:(3+i*2,4+i*2),ledger,lambda:None)
            self.assertEqual(r["research_incumbents"],{"a":"candidate","b":"base"})
            self.assertEqual(len(r["rounds"]),2)
            self.assertFalse(r["production_promotion"])
            self.assertEqual(ledger.verify(),r["ledger_head"])
            self.assertFalse(any(x["kind"]=="promote" for x in ledger.records()))
    def test_duplicate_or_reused_holdout_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(IntegrityError):
                run_review([domain("a")],{"a":(1,2)},lambda n,i,seen:(1,3),Ledger(Path(d)/"ledger"),lambda:None,rounds=1)
    def test_integrity_pin_failure_refused_before_any_run(self):
        with tempfile.TemporaryDirectory() as d:
            def bad():raise IntegrityError("changed verifier")
            l=Ledger(Path(d)/"ledger")
            with self.assertRaises(IntegrityError):run_review([domain("a")],{"a":(1,2)},lambda n,i,seen:(3,4),l,bad)
            self.assertFalse(l.records())
    def test_unbounded_rounds_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):run_review([domain("a")],{"a":(1,2)},lambda n,i,seen:(3,4),Ledger(Path(d)/"ledger"),lambda:None,rounds=100)
    def test_ledger_tampering_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger";l=Ledger(p)
            run_review([domain("a")],{"a":(1,2)},lambda n,i,seen:(3,4),l,lambda:None,rounds=1)
            rows=p.read_text().splitlines();x=json.loads(rows[0]);x["payload"]["round_limit"]=100;rows[0]=json.dumps(x);p.write_text("\n".join(rows)+"\n")
            with self.assertRaises(IntegrityError):Ledger(p)
if __name__=="__main__":unittest.main()
