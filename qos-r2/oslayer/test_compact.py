from __future__ import annotations
from pathlib import Path
import tempfile,unittest,random,json,sqlite3,shutil,subprocess
from qos100k.oslayer.ir import digest,canonical
from qos100k.stream10m.service import Service,VERSION,Refused
from qos100k.stream10m.verify import dense
try:
    from .compact_transfer import analytic_means
    from .compact_cache import CompactProofCache,_check
except ImportError:
    from compact_transfer import analytic_means
    from compact_cache import CompactProofCache,_check

def req(n=10,k=2):return {"version":VERSION,"qubits":n,"cubic_tiles":k}

class CompactTests(unittest.TestCase):
    def test_exact_dense_all_small(self):
        for n in (4,7,10,13,16):
            for k in range(1,(n-1)//3+1):
                a=analytic_means(req(n,k))
                self.assertEqual([(x["numerator"],x["denominator_exponent"])for x in a["observables"]],dense(n,k))
    def test_10m_extreme_patterns(self):
        n=10000000;m=(n-1)//3
        for k in (1,50000,m-1,m):
            a=analytic_means(req(n,k));self.assertLess(a["matrix_products"],1000)
            q=a["observables"]
            self.assertEqual((q[7]["numerator"],q[7]["denominator_exponent"]),((-1)**(m+k+1-int(k==m)),k))
            self.assertEqual((q[8]["numerator"],q[8]["denominator_exponent"]),(1,int(k==m)))
        for r in (req(10000001,1),req(10,4),req(10,True),req(11,2)):
            with self.assertRaises((ValueError,Refused)):analytic_means(r)
    @unittest.skipUnless(shutil.which("g++"),"native C++ compiler required")
    def test_native_fresh_cache_tamper_and_isolation(self):
        with tempfile.TemporaryDirectory()as d:
            s=Service(Path(d)/"jobs.sqlite",Path(d)/"build");cache=CompactProofCache(s);r=cache.fresh("a",req())
            j=r["native_receipt"]["job_id"];anchor=r["native_receipt"]["result_sha256"];original=r["native_receipt"]["result"]
            # Cache must not execute a second native job.
            s.run=lambda *a,**k:(_ for _ in ()).throw(AssertionError("unexpected execution"))
            s.build=lambda *a,**k:(_ for _ in ()).throw(AssertionError("unexpected compilation"))
            hit=cache.reuse("a",req(),j,anchor)
            self.assertEqual(hit["new_native_basis_lanes"],0);self.assertEqual(hit["prior_native_result"],original)
            self.assertTrue(cache.audit_reuse("a",hit["event"]["id"],req(),hit["event_sha256"])["passed"])
            for namespace,request,sha in (("b",req(),anchor),("a",req(10,1),anchor),("a",req(),"0"*64)):
                with self.assertRaises((Refused,KeyError)):cache.reuse(namespace,request,j,sha)
            with self.assertRaises(Refused):cache.audit_reuse("a",hit["event"]["id"],req(),"0"*64)
            with sqlite3.connect(s.db)as db:db.execute("UPDATE phasechain_reuses SET proof_sha=? WHERE id=?",("0"*64,hit["event"]["id"]))
            with self.assertRaises(Refused):cache.audit_reuse("a",hit["event"]["id"],req(),hit["event_sha256"])
            # Alter a native observable beyond the two checked by R1,
            # even if a new forged digest is supplied it fails R2 all-nine.
            z=json.loads(canonical(original));z["native"]["observables"][0]["numerator"]=-z["native"]["observables"][0]["numerator"]
            with self.assertRaises(Refused):_check(req(),z)
            with sqlite3.connect(s.db)as db:db.execute("UPDATE phasechain_jobs SET result=?,result_sha=? WHERE id=?",(canonical(z),digest(z),j))
            with self.assertRaises(Refused):cache.reuse("a",req(),j,anchor)
            with self.assertRaises(Refused):cache.reuse("a",req(),j,digest(z))
            with sqlite3.connect(s.db)as db:db.execute("UPDATE phasechain_jobs SET result=?,result_sha=? WHERE id=?",(canonical(original),anchor,j))
            with s.binary.open("ab")as f:f.write(b"tamper")
            with self.assertRaises(Refused):cache.reuse("a",req(),j,anchor)
    @unittest.skipUnless(shutil.which("g++"),"native C++ compiler required")
    def test_independent_native_medium_holdout(self):
        rng=random.Random(82631)
        with tempfile.TemporaryDirectory()as d:
            s=Service(Path(d)/"jobs.sqlite",Path(d)/"build");s.build()
            for _ in range(24):
                m=rng.randrange(6,500);k=rng.randrange(1,m+1);n=3*m+1;r=req(n,k)
                native=json.loads(subprocess.check_output([str(s.binary),str(n),str(k)],text=True));a=analytic_means(r)
                self.assertEqual([(x["numerator"],x["denominator_exponent"])for x in a["observables"]],
                                 [(x["numerator"],x["denominator_exponent"])for x in native["observables"]])

if __name__=="__main__":unittest.main()
