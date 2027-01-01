"""Independent native protocol and signed control coverage."""
import os
import subprocess
import unittest
from pathlib import Path
import compiler_backend as old
import compiler_r9 as r9
import compiler_r10 as r10

R9=Path(os.environ['NEXUS_R9_MONOMIAL'])
R10=Path(os.environ['NEXUS_R10_MONOMIAL'])
LIB=Path(os.environ['NEXUS_DISCOVER_LIBRARY'])
GEO=Path(os.environ['NEXUS_GEO_DRIVER'])

class Tests(unittest.TestCase):
    def test_native_order_and_cache(self):
        for width,g in [
           (2,[('X',0),('Z',0),('X',0)]),
           (3,[('CCX',0,1,2),('X',0),('CCX',0,1,2)]),
           (4,[('CX',0,1),('X',2),('CX',1,3),('CX',0,1),('X',2)]),
        ]:
            p=old.Program('test',width,tuple(g))
            with r10.NativeSession(R10) as sess:
                a=list(r9.gates_from_native(p,R9,32))
                b=sess.proposals(p,32,0);c=sess.proposals(p,32,0)
                self.assertEqual(a,b);self.assertEqual(b,c)
                self.assertEqual(sess.stats()['builds'],1);self.assertEqual(sess.stats()['hits'],1)

    def test_disjoint_h_gap(self):
        p=old.Program('test',3,(('CX',0,1),('H',2),('CX',0,1)))
        with r10.NativeSession(R10) as sess:
            proposals=sess.proposals(p,32,1)
            self.assertTrue(any(c.gates==( ('H',2),) for _,c in proposals))
            for _,c in proposals: self.assertTrue(old.exact_equivalence(p,c)['full_operator_equal'])

    def test_phase_not_erased(self):
        p=old.Program('test',1,(('X',0),('Z',0),('X',0)))
        q=old.Program('test',1,(('Z',0),))
        with self.assertRaises((ValueError,old.NativeRefusal)):old.exact_equivalence(p,q)

    def test_refusals(self):
        for malformed in ('2 3 0 1\n','0 5 0 1\n','0 2 65 1\n','0 3 1 4\nCCX 0 1 1\n','0 2 2 4\nX 0\n'):
            proc=subprocess.run([str(R10)],input=malformed,text=True,capture_output=True,timeout=10)
            self.assertNotEqual(proc.returncode,0)
        q=old.operation(2,[('H',0)],8);q['input_sha256']='bad'
        r=r10.optimize(q,library=LIB,geo_driver=GEO,native_search=R10)
        self.assertFalse(r['verified']);self.assertIsNone(r['exact_result'])

    def test_session_identity(self):
        q=old.operation(2,[('H',0)],8)
        with r10.NativeSession(R10) as sess:
            r=r10.optimize(q,library=LIB,geo_driver=GEO,native_search=R9,session=sess)
            self.assertFalse(r['verified']);self.assertIsNone(r['exact_result'])

if __name__=='__main__':unittest.main()
