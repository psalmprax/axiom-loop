"""Independent small-domain checks for new exact search and scaled certificate."""
import random
import unittest
from fractions import Fraction
from itertools import combinations
import bb_discovery as bb
import walk
from active import experiment,errors
from qiskit_aer import AerSimulator


class Extension(unittest.TestCase):
    def test_distance_search(self):
        rng=random.Random(27463)
        for _ in range(24):
            l,m=3,3
            a=rng.sample(range(l*m),2)
            b=rng.sample(range(l*m),3)
            hx,hz=bb.matrix(l,m,a,b)
            brute=bb.distance(hx,hz,2*l*m,4)
            mitm=bb.distance_mitm(hx,hz,2*l*m,4)
            self.assertEqual(brute[:2],mitm[:2])
            if mitm[1]:
                witness=mitm[2]
                v=sum(1<<j for j in witness["support"])
                checks,stabilizers=(hx,hz) if witness["type"]=="Z" else (hz,hx)
                self.assertFalse(any((v&r).bit_count()%2 for r in checks))
                self.assertNotEqual(bb.reduce(v,bb.echelon(stabilizers)),0)

    def test_translation(self):
        l,m=3,4
        a,b=[0,1],[0,4,9]
        base=bb.geometry(l,m,a,b,4)
        for g in range(l*m):
            candidate=bb.geometry(l,m,[bb.shift(v,g,l,m) for v in a],b,4)
            self.assertEqual((candidate["k"],candidate["d"]), (base["k"],base["d"]))
        exchanged=bb.geometry(l,m,b,a,4)
        self.assertEqual((exchanged["k"],exchanged["d"]),(base["k"],base["d"]))

    def test_native_walk(self):
        p,w=Fraction(15,15000),345
        f=(1-p)/Fraction(101,100)**w+p*Fraction(101,100)**w
        top=(f.numerator*walk.S+f.denominator-1)//f.denominator
        e=[[0,1,0,15,w,top],[0,2,1,15,w,top],[1,3,0,15,w,top]]
        g=dict(graph=e,vertices=4,boundary1=[2],boundary0=[3],projected_detectors=2,
               edge_q_denominator=15000,basis="x",distance=3,physical_qubits=5)
        result=walk.bound(g,8)
        exact=Fraction(top,walk.S)**3
        self.assertGreaterEqual(Fraction(result["risk_upper"]),exact)
        self.assertLess(Fraction(result["risk_upper"])-exact,Fraction(1,10**30))
        self.assertEqual(Fraction(result["tail"]),0)
        e[0][-1]-=1
        with self.assertRaises(ValueError):
            walk.bound(g,8)

    def test_campaign_replay_order(self):
        from unittest.mock import patch
        from validate import compare
        rows=[dict(config={"word":"2020"},seed=1,errors=0),
              dict(config={"word":"0202"},seed=2,errors=1)]
        with patch("validate.read",return_value={"jobs":rows}):
            compare("campaign",{"jobs":rows[::-1]})
            with self.assertRaises(ValueError):
                compare("campaign",{"jobs":[{**rows[1],"errors":0},rows[0]]})

    def test_universal_gate(self):
        from universal import audit
        r=audit()
        self.assertEqual(r["logical_gate_set"],["H","CX","T"])
        self.assertEqual(r["independent_statevector_branches"],64)
        self.assertEqual(r["readout_recovery_cases"],128)

    def test_active_feedback(self):
        sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
        fault=(0,0,5,"Y")
        for basis in "xz":
            qc,truth=experiment(basis,2,fault)
            counts=sim.run(qc,shots=8,seed_simulator=23).result().get_counts()
            self.assertEqual(errors(counts,truth,fault),(0,0))


if __name__=="__main__":
    unittest.main()
