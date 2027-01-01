import unittest
from phase_coalesced import *
class TestCoalesced(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records=json.loads(CERT.read_text())['records']
        cls.table=validate_table(cls.records)
    def test_partition(self):
        for m in range(1,18):
            for k in range(1,m+1):
                for q in range(9):
                    rows=runs(q,3*m+1,k)
                    expanded=[p for a,b,p in rows for _ in range(b-a)]
                    self.assertEqual(expanded,[pattern(q,i,3*m+1,k) for i in range(m)])
                    self.assertTrue(all(x[2]!=y[2] for x,y in zip(rows,rows[1:])))
    def test_frozen_parent(self):
        req=json.loads(FIRST.read_text())['request']
        first=execute(req,self.table);new=coalesced(req,self.table)
        self.assertEqual(new['observables'],first['observables'])
        self.assertEqual((new['run_count'],new['vector_matrix_products'],new['zero_run_skips']),(24,16,8))
        self.assertEqual(new,coalesced(req,CheckedOnUse(self.records)))
    def test_tamper(self):
        req=json.loads(FIRST.read_text())['request']
        recs=[dict(r) for r in self.records]; key=runs(0,req['qubits'],req['cubic_tiles'])[0][2]
        next(r for r in recs if (r['cubic'],r['x'],r['z'])==key)['lambda']+=1
        with self.assertRaises(ValueError):coalesced(req,CheckedOnUse(recs))
if __name__=='__main__':unittest.main()
